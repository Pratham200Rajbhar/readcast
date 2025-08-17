from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.routes import get_current_user
from app.db import get_db
from app.models import Progress, User
from app.schemas import ProgressCreate, ProgressResponse, ProgressUpdate

router = APIRouter(prefix="/progress", tags=["progress"])


@router.post("", response_model=ProgressResponse)
async def update_progress(
    progress_data: ProgressCreate,
    current_user: Annotated[User, Depends(get_current_user)] = None,
    db: Annotated[Session, Depends(get_db)] = None
):
    """
    Update or create user's reading progress for a book chapter.
    
    Args:
        progress_data: Progress data to update
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        ProgressResponse: Updated progress information
    """
    # Verify book belongs to user
    from app.models import Book, Chapter
    
    book = db.query(Book).filter(
        Book.id == progress_data.book_id,
        Book.user_id == current_user.id
    ).first()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found"
        )
    
    # Verify chapter belongs to book
    chapter = db.query(Chapter).filter(
        Chapter.id == progress_data.chapter_id,
        Chapter.book_id == progress_data.book_id
    ).first()
    
    if not chapter:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chapter not found"
        )
    
    # Check if progress record already exists
    existing_progress = db.query(Progress).filter(
        Progress.user_id == current_user.id,
        Progress.book_id == progress_data.book_id
    ).first()
    
    if existing_progress:
        # Update existing progress
        existing_progress.chapter_id = progress_data.chapter_id
        existing_progress.position_seconds = progress_data.position_seconds
        db.commit()
        db.refresh(existing_progress)
        return ProgressResponse.from_orm(existing_progress)
    else:
        # Create new progress record
        new_progress = Progress(
            user_id=current_user.id,
            book_id=progress_data.book_id,
            chapter_id=progress_data.chapter_id,
            position_seconds=progress_data.position_seconds
        )
        
        db.add(new_progress)
        db.commit()
        db.refresh(new_progress)
        return ProgressResponse.from_orm(new_progress)


@router.get("/{book_id}", response_model=ProgressResponse)
async def get_progress(
    book_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)] = None,
    db: Annotated[Session, Depends(get_db)] = None
):
    """
    Get user's reading progress for a specific book.
    
    Args:
        book_id: Book ID to get progress for
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        ProgressResponse: User's progress information
    """
    # Verify book belongs to user
    from app.models import Book
    
    book = db.query(Book).filter(
        Book.id == book_id,
        Book.user_id == current_user.id
    ).first()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found"
        )
    
    # Get progress
    progress = db.query(Progress).filter(
        Progress.user_id == current_user.id,
        Progress.book_id == book_id
    ).first()
    
    if not progress:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No progress found for this book"
        )
    
    return ProgressResponse.from_orm(progress)


@router.patch("/{book_id}", response_model=ProgressResponse)
async def update_progress_position(
    book_id: UUID,
    progress_update: ProgressUpdate,
    current_user: Annotated[User, Depends(get_current_user)] = None,
    db: Annotated[Session, Depends(get_db)] = None
):
    """
    Update just the position of existing progress.
    
    Args:
        book_id: Book ID
        progress_update: Progress update data
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        ProgressResponse: Updated progress information
    """
    # Verify book belongs to user
    from app.models import Book
    
    book = db.query(Book).filter(
        Book.id == book_id,
        Book.user_id == current_user.id
    ).first()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found"
        )
    
    # Get existing progress
    progress = db.query(Progress).filter(
        Progress.user_id == current_user.id,
        Progress.book_id == book_id
    ).first()
    
    if not progress:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No progress found for this book"
        )
    
    # Update position
    progress.position_seconds = progress_update.position_seconds
    db.commit()
    db.refresh(progress)
    
    return ProgressResponse.from_orm(progress)
