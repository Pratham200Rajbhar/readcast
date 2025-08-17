import asyncio
import os
from io import BytesIO
from typing import List
from uuid import UUID

import aiofiles
import aiohttp
from celery import Celery
from sqlalchemy.orm import Session

from app.books.ai import chapter_segmenter, text_extractor
from app.books.service import storage_service
from app.config import settings, celery_config
from app.db import get_db_context
from app.models import Book, BookStatus, Chapter, Task, TaskStatus

# Initialize Celery app
celery_app = Celery("readcast_worker")
celery_app.config_from_object(celery_config)


class TTSService:
    """Text-to-Speech service for generating audio from text."""
    
    @staticmethod
    async def generate_audio_openai(text: str, voice: str = "alloy") -> bytes:
        """
        Generate audio using OpenAI TTS.
        
        Args:
            text: Text to convert to speech
            voice: Voice to use
            
        Returns:
            bytes: Audio data
        """
        import openai
        
        try:
            response = await openai.Audio.acreate(
                model="tts-1",
                voice=voice,
                input=text
            )
            
            return response.content
            
        except Exception as e:
            raise ValueError(f"OpenAI TTS failed: {str(e)}")
    
    @staticmethod
    def chunk_text(text: str, max_chars: int = 4000) -> List[str]:
        """
        Split text into chunks for TTS processing.
        
        Args:
            text: Text to chunk
            max_chars: Maximum characters per chunk
            
        Returns:
            List[str]: List of text chunks
        """
        if len(text) <= max_chars:
            return [text]
        
        chunks = []
        current_chunk = ""
        
        # Split by sentences first
        sentences = text.split('. ')
        
        for sentence in sentences:
            if len(current_chunk) + len(sentence) + 2 <= max_chars:
                current_chunk += sentence + ". "
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + ". "
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    @staticmethod
    async def merge_audio_chunks(audio_chunks: List[bytes]) -> bytes:
        """
        Merge multiple audio chunks into a single file.
        
        Args:
            audio_chunks: List of audio data chunks
            
        Returns:
            bytes: Merged audio data
        """
        # For MP3 files, we can simply concatenate
        # For production, consider using pydub for proper audio merging
        merged_audio = b''.join(audio_chunks)
        return merged_audio


tts_service = TTSService()


@celery_app.task(bind=True)
def process_book_task(self, book_id: str):
    """
    Main task to process a book: extract text, segment chapters, generate audio.
    
    Args:
        book_id: Book ID to process
    """
    try:
        with get_db_context() as db:
            # Update task status
            task = db.query(Task).filter(
                Task.celery_task_id == self.request.id
            ).first()
            
            if task:
                task.status = TaskStatus.PROCESSING
                task.progress = 0
                db.commit()
            
            # Get book
            book = db.query(Book).filter(Book.id == UUID(book_id)).first()
            if not book:
                raise ValueError("Book not found")
            
            # Update book status
            book.status = BookStatus.PROCESSING
            db.commit()
            
            # Step 1: Download and extract text (20% progress)
            if task:
                task.progress = 10
                db.commit()
            
            file_content = download_file_from_storage(book.original_file_url)
            text = extract_text_from_file(file_content, book.original_filename)
            
            if task:
                task.progress = 20
                db.commit()
            
            # Step 2: Segment chapters (40% progress)
            chapters_data = asyncio.run(chapter_segmenter.segment_text(text))
            
            if task:
                task.progress = 40
                db.commit()
            
            # Step 3: Create chapter records (50% progress)
            chapters = []
            for i, chapter_data in enumerate(chapters_data):
                chapter = Chapter(
                    book_id=book.id,
                    number=chapter_data['number'],
                    title=chapter_data['title'],
                    text_content=chapter_data['content']
                )
                db.add(chapter)
                chapters.append(chapter)
            
            db.commit()
            
            # Update book with chapter count
            book.total_chapters = len(chapters)
            db.commit()
            
            if task:
                task.progress = 50
                db.commit()
            
            # Step 4: Generate audio for each chapter (50-95% progress)
            progress_per_chapter = 45 / len(chapters) if chapters else 0
            
            for i, chapter in enumerate(chapters):
                try:
                    audio_data = asyncio.run(generate_chapter_audio(chapter.text_content))
                    
                    # Upload audio to Supabase Storage
                    audio_key = f"audio/{book.user_id}/{book.id}/{chapter.id}.mp3"
                    audio_url = upload_audio_to_storage(audio_data, audio_key)
                    
                    # Update chapter with audio URL
                    chapter.audio_url = audio_url
                    book.processed_chapters += 1
                    
                    db.commit()
                    
                    # Update progress
                    if task:
                        task.progress = 50 + int((i + 1) * progress_per_chapter)
                        db.commit()
                        
                except Exception as e:
                    print(f"Failed to generate audio for chapter {chapter.number}: {e}")
                    # Continue with other chapters
            
            # Step 5: Mark as completed (100% progress)
            book.status = BookStatus.READY
            db.commit()
            
            if task:
                task.status = TaskStatus.COMPLETED
                task.progress = 100
                db.commit()
            
            return {"status": "success", "book_id": book_id}
            
    except Exception as e:
        # Handle errors
        with get_db_context() as db:
            book = db.query(Book).filter(Book.id == UUID(book_id)).first()
            if book:
                book.status = BookStatus.FAILED
                book.error_message = str(e)
                db.commit()
            
            task = db.query(Task).filter(
                Task.celery_task_id == self.request.id
            ).first()
            if task:
                task.status = TaskStatus.FAILED
                task.error_message = str(e)
                db.commit()
        
        raise


def download_file_from_storage(file_url: str) -> bytes:
    """Download file from Supabase Storage URL."""
    import requests
    
    response = requests.get(file_url)
    response.raise_for_status()
    return response.content


def extract_text_from_file(file_content: bytes, filename: str) -> str:
    """Extract text from file based on extension."""
    file_ext = os.path.splitext(filename.lower())[1]
    
    if file_ext == '.pdf':
        return text_extractor.extract_from_pdf(file_content)
    elif file_ext == '.docx':
        return text_extractor.extract_from_docx(file_content)
    elif file_ext == '.txt':
        return text_extractor.extract_from_txt(file_content)
    elif file_ext == '.epub':
        return text_extractor.extract_from_epub(file_content)
    else:
        raise ValueError(f"Unsupported file type: {file_ext}")


async def generate_chapter_audio(text: str) -> bytes:
    """Generate audio for a chapter."""
    if settings.TTS_PROVIDER == "openai":
        # Chunk text if too long
        chunks = tts_service.chunk_text(text, settings.TTS_CHUNK_SIZE)
        
        if len(chunks) == 1:
            return await tts_service.generate_audio_openai(text, settings.TTS_VOICE)
        else:
            # Generate audio for each chunk and merge
            audio_chunks = []
            for chunk in chunks:
                audio_data = await tts_service.generate_audio_openai(chunk, settings.TTS_VOICE)
                audio_chunks.append(audio_data)
            
            return await tts_service.merge_audio_chunks(audio_chunks)
    else:
        raise ValueError(f"Unsupported TTS provider: {settings.TTS_PROVIDER}")


def upload_audio_to_storage(audio_data: bytes, key: str) -> str:
    """Upload audio data to Supabase Storage."""
    try:
        # Create a temporary file-like object for the audio data
        from io import BytesIO
        audio_file = BytesIO(audio_data)
        
        # Upload to Supabase Storage
        res = storage_service.supabase.storage.from_(storage_service.bucket_name).upload(
            path=key,
            file=audio_data,
            file_options={"content-type": "audio/mpeg"}
        )
        
        if res.error:
            raise Exception(res.error.message)
        
        # Get public URL
        public_url = storage_service.supabase.storage.from_(storage_service.bucket_name).get_public_url(key)
        return public_url
        
    except Exception as e:
        raise ValueError(f"Failed to upload audio to Supabase Storage: {str(e)}")


@celery_app.task
def segment_chapters_task(book_id: str):
    """
    Task to segment book into chapters (can be run separately).
    
    Args:
        book_id: Book ID to process
    """
    # Implementation similar to process_book_task but only for segmentation
    pass


@celery_app.task
def generate_audio_task(chapter_id: str):
    """
    Task to generate audio for a specific chapter.
    
    Args:
        chapter_id: Chapter ID to process
    """
    # Implementation for generating audio for individual chapters
    pass
