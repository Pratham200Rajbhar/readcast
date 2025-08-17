import os
from typing import List, Optional
from uuid import UUID

import aiofiles
from supabase import create_client, Client
from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Book, BookStatus, User


class SupabaseStorageService:
    """Service for Supabase storage operations."""
    
    def __init__(self):
        self.supabase: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
        self.bucket_name = settings.SUPABASE_STORAGE_BUCKET
    
    async def upload_file(self, file: UploadFile, key: str) -> str:
        """
        Upload a file to Supabase Storage.
        
        Args:
            file: File to upload
            key: Storage object key
            
        Returns:
            str: Public URL or signed URL
        """
        try:
            # Read file content
            content = await file.read()
            
            # Upload to Supabase Storage
            res = self.supabase.storage.from_(self.bucket_name).upload(
                path=key,
                file=content,
                file_options={
                    "content-type": file.content_type or 'application/octet-stream'
                }
            )
            
            if res.error:
                raise Exception(res.error.message)
            
            # Get public URL
            public_url = self.supabase.storage.from_(self.bucket_name).get_public_url(key)
            return public_url
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload file to storage: {str(e)}"
            )
    
    def get_presigned_url(self, key: str, expiration: int = 3600) -> str:
        """
        Generate a signed URL for accessing a Supabase Storage object.
        
        Args:
            key: Storage object key
            expiration: URL expiration time in seconds
            
        Returns:
            str: Signed URL
        """
        try:
            res = self.supabase.storage.from_(self.bucket_name).create_signed_url(
                path=key,
                expires_in=expiration
            )
            
            if res.error:
                raise Exception(res.error.message)
                
            return res.data.get('signedURL')
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to generate signed URL: {str(e)}"
            )
    
    def delete_file(self, key: str) -> bool:
        """
        Delete a file from Supabase Storage.
        
        Args:
            key: Storage object key
            
        Returns:
            bool: True if successful
        """
        try:
            res = self.supabase.storage.from_(self.bucket_name).remove([key])
            return not res.error
        except Exception:
            return False


class FileValidationService:
    """Service for validating uploaded files."""
    
    @staticmethod
    def validate_file_type(filename: str) -> bool:
        """
        Validate file type based on extension.
        
        Args:
            filename: Name of the file
            
        Returns:
            bool: True if file type is allowed
        """
        if not filename:
            return False
            
        file_ext = os.path.splitext(filename.lower())[1]
        return file_ext in settings.ALLOWED_FILE_TYPES
    
    @staticmethod
    def validate_file_size(file: UploadFile) -> bool:
        """
        Validate file size.
        
        Args:
            file: Uploaded file
            
        Returns:
            bool: True if file size is within limits
        """
        # Note: This is approximate as we can't get exact size without reading
        # In production, you might want to implement streaming validation
        return True  # Placeholder - implement size checking logic
    
    @staticmethod
    async def validate_file_content(file: UploadFile) -> bool:
        """
        Validate file content (basic checks).
        
        Args:
            file: Uploaded file
            
        Returns:
            bool: True if file content is valid
        """
        # Reset file position
        await file.seek(0)
        
        # Read first few bytes to check file signature
        header = await file.read(1024)
        await file.seek(0)
        
        # Basic file signature validation
        # PDF: starts with %PDF
        # EPUB: is a ZIP file
        # TXT: should be readable text
        
        if file.filename.lower().endswith('.pdf'):
            return header.startswith(b'%PDF')
        elif file.filename.lower().endswith('.epub'):
            return header.startswith(b'PK')  # ZIP signature
        elif file.filename.lower().endswith('.txt'):
            try:
                header.decode('utf-8')
                return True
            except UnicodeDecodeError:
                return False
        
        return True  # Default to True for other types


class BookService:
    """Service for book-related operations."""
    
    def __init__(self):
        self.storage_service = SupabaseStorageService()
        self.validation_service = FileValidationService()
    
    def get_user_books(self, db: Session, user: User, skip: int = 0, limit: int = 100) -> List[Book]:
        """
        Get books for a user.
        
        Args:
            db: Database session
            user: User object
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[Book]: List of user's books
        """
        return db.query(Book).filter(
            Book.user_id == user.id
        ).offset(skip).limit(limit).all()
    
    def get_book_by_id(self, db: Session, book_id: UUID, user: User) -> Optional[Book]:
        """
        Get a specific book by ID for a user.
        
        Args:
            db: Database session
            book_id: Book ID
            user: User object
            
        Returns:
            Optional[Book]: Book if found and belongs to user, None otherwise
        """
        return db.query(Book).filter(
            Book.id == book_id,
            Book.user_id == user.id
        ).first()
    
    async def create_book_from_upload(
        self, 
        db: Session, 
        user: User, 
        file: UploadFile, 
        title: Optional[str] = None
    ) -> Book:
        """
        Create a book from uploaded file.
        
        Args:
            db: Database session
            user: User object
            file: Uploaded file
            title: Optional book title
            
        Returns:
            Book: Created book object
        """
        # Validate file
        if not self.validation_service.validate_file_type(file.filename):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported file type"
            )
        
        if not await self.validation_service.validate_file_content(file):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid file content"
            )
        
        # Use filename as title if not provided
        if not title:
            title = os.path.splitext(file.filename)[0]
        
        # Generate storage key
        import uuid
        file_id = str(uuid.uuid4())
        file_ext = os.path.splitext(file.filename)[1]
        storage_key = f"books/{user.id}/{file_id}{file_ext}"
        
        # Upload file to Supabase Storage
        file_url = await self.storage_service.upload_file(file, storage_key)
        
        # Create book record
        book = Book(
            user_id=user.id,
            title=title,
            original_filename=file.filename,
            original_file_url=file_url,
            status=BookStatus.QUEUED
        )
        
        db.add(book)
        db.commit()
        db.refresh(book)
        
        return book
    
    def update_book_status(
        self, 
        db: Session, 
        book_id: UUID, 
        status: BookStatus, 
        error_message: Optional[str] = None
    ) -> Optional[Book]:
        """
        Update book status.
        
        Args:
            db: Database session
            book_id: Book ID
            status: New status
            error_message: Optional error message
            
        Returns:
            Optional[Book]: Updated book if found
        """
        book = db.query(Book).filter(Book.id == book_id).first()
        if book:
            book.status = status
            if error_message:
                book.error_message = error_message
            db.commit()
            db.refresh(book)
        return book


# Global service instances
storage_service = SupabaseStorageService()
file_validation_service = FileValidationService()
book_service = BookService()
