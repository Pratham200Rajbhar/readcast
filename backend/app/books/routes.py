from typing import Annotated, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.auth.routes import get_current_user
from app.books.service import book_service, storage_service
from app.books.tasks import process_book_task
from app.db import get_db
from app.models import Book, Chapter, Task, TaskStatus, User
from app.schemas import (
    BookDetailResponse,
    BookListResponse,
    BookResponse,
    ChapterAudioResponse,
    ChapterResponse,
    FileUploadResponse,
    TaskStatusResponse
)

router = APIRouter(prefix="/books", tags=["books"])


@router.post("/upload", response_model=FileUploadResponse)
async def upload_book(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    current_user: Annotated[User, Depends(get_current_user)] = None,
    db: Annotated[Session, Depends(get_db)] = None
):
    """
    Upload a book file and start processing.
    
    Args:
        file: Book file to upload (PDF, EPUB, TXT, DOCX)
        title: Optional book title (defaults to filename)
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        FileUploadResponse: Upload response with task ID
    """
    try:
        # Create book record and upload file
        book = await book_service.create_book_from_upload(db, current_user, file, title)
        
        # Start background processing
        task = process_book_task.delay(str(book.id))
        
        # Create task record
        db_task = Task(
            book_id=book.id,
            task_type="process_book",
            status=TaskStatus.QUEUED,
            celery_task_id=task.id
        )
        db.add(db_task)
        db.commit()
        
        return FileUploadResponse(
            task_id=db_task.id,
            message="File uploaded successfully, processing started"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload book: {str(e)}"
        )


@router.get("/status/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(
    task_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)] = None,
    db: Annotated[Session, Depends(get_db)] = None
):
    """
    Get the status of a book processing task.
    
    Args:
        task_id: Task ID to check
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        TaskStatusResponse: Task status information
    """
    # Get task from database
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Verify task belongs to current user
    book = db.query(Book).filter(Book.id == task.book_id).first()
    if not book or book.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Return task status
    response_data = {
        "status": task.status,
        "progress": task.progress if task.status == TaskStatus.PROCESSING else None,
        "book_id": book.id if task.status == TaskStatus.COMPLETED else None,
        "error": task.error_message if task.status == TaskStatus.FAILED else None
    }
    
    return TaskStatusResponse(**response_data)


@router.get("", response_model=BookListResponse)
async def list_books(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user: Annotated[User, Depends(get_current_user)] = None,
    db: Annotated[Session, Depends(get_db)] = None
):
    """
    List all books for the current user.
    
    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        BookListResponse: List of user's books
    """
    books = book_service.get_user_books(db, current_user, skip, limit)
    total = db.query(Book).filter(Book.user_id == current_user.id).count()
    
    return BookListResponse(
        books=[BookResponse.from_orm(book) for book in books],
        total=total
    )


@router.get("/{book_id}", response_model=BookDetailResponse)
async def get_book(
    book_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)] = None,
    db: Annotated[Session, Depends(get_db)] = None
):
    """
    Get detailed information about a specific book.
    
    Args:
        book_id: Book ID
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        BookDetailResponse: Detailed book information with chapters
    """
    book = book_service.get_book_by_id(db, book_id, current_user)
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found"
        )
    
    # Load chapters
    chapters = db.query(Chapter).filter(
        Chapter.book_id == book_id
    ).order_by(Chapter.number).all()
    
    return BookDetailResponse(
        **BookResponse.from_orm(book).dict(),
        chapters=[ChapterResponse.from_orm(chapter) for chapter in chapters]
    )


@router.get("/{book_id}/chapters/{chapter_id}/audio", response_model=ChapterAudioResponse)
async def get_chapter_audio(
    book_id: UUID,
    chapter_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)] = None,
    db: Annotated[Session, Depends(get_db)] = None
):
    """
    Get presigned URL for chapter audio.
    
    Args:
        book_id: Book ID
        chapter_id: Chapter ID
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        ChapterAudioResponse: Presigned URL for audio file
    """
    # Verify book belongs to user
    book = book_service.get_book_by_id(db, book_id, current_user)
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found"
        )
    
    # Get chapter
    chapter = db.query(Chapter).filter(
        Chapter.id == chapter_id,
        Chapter.book_id == book_id
    ).first()
    
    if not chapter:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chapter not found"
        )
    
    if not chapter.audio_url:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audio not available for this chapter"
        )
    
    # Extract storage key from URL
    # Assuming URL format: https://supabase-url/storage/v1/object/public/bucket/key
    try:
        # For Supabase URLs, extract the key from the path
        url_parts = chapter.audio_url.split('/')
        storage_key = '/'.join(url_parts[url_parts.index(storage_service.bucket_name) + 1:])
        presigned_url = storage_service.get_presigned_url(storage_key)
        
        return ChapterAudioResponse(
            presigned_url=presigned_url,
            expires_in=3600
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate audio URL"
        )
