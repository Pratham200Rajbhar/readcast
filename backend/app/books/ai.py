import io
import os
import re
from typing import List, Tuple
from uuid import UUID

import openai
import tiktoken
from PyPDF2 import PdfReader
from docx import Document

from app.config import settings

# Initialize OpenAI client
openai.api_key = settings.OPENAI_API_KEY


class TextExtractor:
    """Service for extracting text from different file formats."""
    
    @staticmethod
    def extract_from_pdf(file_content: bytes) -> str:
        """
        Extract text from PDF file.
        
        Args:
            file_content: PDF file content as bytes
            
        Returns:
            str: Extracted text
        """
        try:
            pdf_file = io.BytesIO(file_content)
            pdf_reader = PdfReader(pdf_file)
            
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            
            return text.strip()
        except Exception as e:
            raise ValueError(f"Failed to extract text from PDF: {str(e)}")
    
    @staticmethod
    def extract_from_docx(file_content: bytes) -> str:
        """
        Extract text from DOCX file.
        
        Args:
            file_content: DOCX file content as bytes
            
        Returns:
            str: Extracted text
        """
        try:
            doc_file = io.BytesIO(file_content)
            doc = Document(doc_file)
            
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            return text.strip()
        except Exception as e:
            raise ValueError(f"Failed to extract text from DOCX: {str(e)}")
    
    @staticmethod
    def extract_from_txt(file_content: bytes) -> str:
        """
        Extract text from TXT file.
        
        Args:
            file_content: TXT file content as bytes
            
        Returns:
            str: Extracted text
        """
        try:
            return file_content.decode('utf-8').strip()
        except UnicodeDecodeError:
            # Try with different encodings
            for encoding in ['latin-1', 'cp1252', 'iso-8859-1']:
                try:
                    return file_content.decode(encoding).strip()
                except UnicodeDecodeError:
                    continue
            raise ValueError("Unable to decode text file")
    
    @staticmethod
    def extract_from_epub(file_content: bytes) -> str:
        """
        Extract text from EPUB file.
        
        Args:
            file_content: EPUB file content as bytes
            
        Returns:
            str: Extracted text
        """
        try:
            import ebooklib
            from ebooklib import epub
            from bs4 import BeautifulSoup
            
            epub_file = io.BytesIO(file_content)
            book = epub.read_epub(epub_file)
            
            text = ""
            for item in book.get_items():
                if item.get_type() == ebooklib.ITEM_DOCUMENT:
                    soup = BeautifulSoup(item.get_content(), 'html.parser')
                    text += soup.get_text() + "\n"
            
            return text.strip()
        except Exception as e:
            raise ValueError(f"Failed to extract text from EPUB: {str(e)}")


class TextCleaner:
    """Service for cleaning and preprocessing extracted text."""
    
    @staticmethod
    def clean_text(text: str) -> str:
        """
        Clean extracted text by removing unwanted elements.
        
        Args:
            text: Raw extracted text
            
        Returns:
            str: Cleaned text
        """
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove page numbers (simple patterns)
        text = re.sub(r'\n\s*\d+\s*\n', '\n', text)
        
        # Remove headers/footers (basic patterns)
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            # Skip very short lines that might be page numbers or artifacts
            if len(line) < 3:
                continue
            # Skip lines that are only numbers
            if line.isdigit():
                continue
            cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines).strip()


class ChapterSegmenter:
    """Service for segmenting text into chapters using AI and heuristics."""
    
    def __init__(self):
        self.encoding = tiktoken.get_encoding("cl100k_base")
    
    def count_tokens(self, text: str) -> int:
        """Count tokens in text."""
        return len(self.encoding.encode(text))
    
    def detect_chapters_heuristic(self, text: str) -> List[Tuple[int, str]]:
        """
        Detect chapters using heuristic patterns.
        
        Args:
            text: Book text
            
        Returns:
            List[Tuple[int, str]]: List of (position, title) tuples
        """
        chapter_patterns = [
            r'^Chapter\s+(\d+|[IVX]+).*$',
            r'^CHAPTER\s+(\d+|[IVX]+).*$',
            r'^Part\s+(\d+|[IVX]+).*$',
            r'^PART\s+(\d+|[IVX]+).*$',
            r'^Section\s+(\d+|[IVX]+).*$',
            r'^\d+\.\s+.*$',  # Numbered sections
        ]
        
        chapters = []
        lines = text.split('\n')
        
        for i, line in enumerate(lines):
            line = line.strip()
            for pattern in chapter_patterns:
                if re.match(pattern, line, re.MULTILINE | re.IGNORECASE):
                    # Find the position in the original text
                    position = text.find(line)
                    if position != -1:
                        chapters.append((position, line))
                    break
        
        return sorted(chapters, key=lambda x: x[0])
    
    async def segment_with_ai(self, text: str, max_chapters: int = 50) -> List[Tuple[int, str]]:
        """
        Use AI to segment text into logical chapters.
        
        Args:
            text: Book text
            max_chapters: Maximum number of chapters to create
            
        Returns:
            List[Tuple[int, str]]: List of (position, title) tuples
        """
        try:
            # Prepare text for AI analysis (chunk if too long)
            max_tokens = 3000
            
            if self.count_tokens(text) > max_tokens:
                # Analyze first portion to understand structure
                truncated_text = text[:max_tokens * 3]  # Approximate character to token ratio
            else:
                truncated_text = text
            
            prompt = f"""
            Analyze this book text and identify logical chapter breaks. 
            Return a list of chapter titles and their approximate positions.
            
            Guidelines:
            - Look for natural story or topic breaks
            - Aim for 10-30 chapters depending on book length
            - Each chapter should be substantial (at least 1000 words ideally)
            - Provide clear, descriptive chapter titles
            
            Format your response as:
            CHAPTER_START: [position] | [title]
            
            Text to analyze:
            {truncated_text[:2000]}...
            """
            
            response = await openai.ChatCompletion.acreate(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an expert at analyzing book structure and creating logical chapter divisions."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1000,
                temperature=0.3
            )
            
            # Parse AI response
            chapters = []
            response_text = response.choices[0].message.content
            
            for line in response_text.split('\n'):
                if 'CHAPTER_START:' in line:
                    try:
                        parts = line.split('|')
                        position_part = parts[0].replace('CHAPTER_START:', '').strip()
                        title_part = parts[1].strip() if len(parts) > 1 else f"Chapter {len(chapters) + 1}"
                        
                        # Extract position (might be approximate)
                        position_match = re.search(r'\d+', position_part)
                        if position_match:
                            position = int(position_match.group())
                            chapters.append((position, title_part))
                    except (ValueError, IndexError):
                        continue
            
            return sorted(chapters, key=lambda x: x[0])
            
        except Exception as e:
            # Fallback to heuristic method if AI fails
            print(f"AI segmentation failed: {e}")
            return self.detect_chapters_heuristic(text)
    
    def create_chapters(self, text: str, chapter_breaks: List[Tuple[int, str]]) -> List[dict]:
        """
        Create chapter objects from text and break points.
        
        Args:
            text: Full book text
            chapter_breaks: List of (position, title) tuples
            
        Returns:
            List[dict]: List of chapter dictionaries
        """
        if not chapter_breaks:
            # Create a single chapter if no breaks found
            return [{
                'number': 1,
                'title': 'Chapter 1',
                'content': text
            }]
        
        chapters = []
        
        for i, (position, title) in enumerate(chapter_breaks):
            # Determine end position
            if i < len(chapter_breaks) - 1:
                end_position = chapter_breaks[i + 1][0]
                content = text[position:end_position].strip()
            else:
                content = text[position:].strip()
            
            # Only add if content is substantial
            if len(content.strip()) > 100:  # Minimum content length
                chapters.append({
                    'number': len(chapters) + 1,
                    'title': title,
                    'content': content
                })
        
        return chapters
    
    async def segment_text(self, text: str) -> List[dict]:
        """
        Main method to segment text into chapters.
        
        Args:
            text: Book text to segment
            
        Returns:
            List[dict]: List of chapter dictionaries
        """
        # Clean text first
        cleaned_text = TextCleaner.clean_text(text)
        
        # Try heuristic detection first
        heuristic_chapters = self.detect_chapters_heuristic(cleaned_text)
        
        if len(heuristic_chapters) >= 3:  # If we found good chapters
            chapters = self.create_chapters(cleaned_text, heuristic_chapters)
        else:
            # Use AI segmentation for books without clear chapter markers
            ai_chapters = await self.segment_with_ai(cleaned_text)
            chapters = self.create_chapters(cleaned_text, ai_chapters)
        
        # Ensure we have at least one chapter
        if not chapters:
            chapters = [{
                'number': 1,
                'title': 'Chapter 1',
                'content': cleaned_text
            }]
        
        return chapters


# Global instances
text_extractor = TextExtractor()
text_cleaner = TextCleaner()
chapter_segmenter = ChapterSegmenter()
