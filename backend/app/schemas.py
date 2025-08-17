from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, validator

from app.models import BookStatus, TaskStatus


# Base schemas
class BaseSchema(BaseModel):
    class Config:
        from_attributes = True


# User schemas
class UserBase(BaseModel):
    email: EmailStr


class UserCreate(UserBase):
    password: str = Field(..., min_length=8)


class UserResponse(UserBase):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True


class UserLogin(BaseModel):
    email: EmailStr
    password: str


# Token schemas
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    email: Optional[str] = None


# Book schemas
class BookBase(BaseModel):
    title: str = Field(..., max_length=255)


class BookCreate(BookBase):
    pass


class BookUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)


class BookResponse(BookBase):
    id: UUID
    user_id: UUID
    status: BookStatus
    original_filename: Optional[str]
    error_message: Optional[str]
    total_chapters: int
    processed_chapters: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class BookListResponse(BaseModel):
    books: List[BookResponse]
    total: int


class BookDetailResponse(BookResponse):
    chapters: List["ChapterResponse"]


# Chapter schemas
class ChapterBase(BaseModel):
    number: int
    title: str = Field(..., max_length=255)


class ChapterCreate(ChapterBase):
    text_content: str
    book_id: UUID


class ChapterResponse(ChapterBase):
    id: UUID
    book_id: UUID
    audio_url: Optional[str]
    audio_duration_seconds: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


class ChapterAudioResponse(BaseModel):
    presigned_url: str
    expires_in: int = 3600  # 1 hour


# Task schemas
class TaskBase(BaseModel):
    task_type: str


class TaskCreate(TaskBase):
    book_id: UUID


class TaskResponse(TaskBase):
    id: UUID
    book_id: UUID
    status: TaskStatus
    progress: int
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


class TaskStatusResponse(BaseModel):
    status: TaskStatus
    progress: Optional[int] = None
    book_id: Optional[UUID] = None
    error: Optional[str] = None


# Progress schemas
class ProgressBase(BaseModel):
    position_seconds: int = Field(..., ge=0)


class ProgressCreate(ProgressBase):
    book_id: UUID
    chapter_id: UUID


class ProgressUpdate(ProgressBase):
    pass


class ProgressResponse(ProgressBase):
    id: UUID
    user_id: UUID
    book_id: UUID
    chapter_id: UUID
    updated_at: datetime

    class Config:
        from_attributes = True


# File upload schemas
class FileUploadResponse(BaseModel):
    task_id: UUID
    message: str = "File uploaded successfully, processing started"


# Error schemas
class ErrorResponse(BaseModel):
    detail: str
    error_code: Optional[str] = None


class ValidationError(BaseModel):
    detail: List[dict]


# Update forward references
BookDetailResponse.model_rebuild()
