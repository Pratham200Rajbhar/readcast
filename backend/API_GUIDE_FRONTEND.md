# ReadCast API Guide for Frontend Developers

## Overview

ReadCast is an AI-powered audiobook platform with a FastAPI backend that handles user authentication, book uploads, AI-based chapter segmentation, text-to-speech conversion, and progress tracking.

**Base URL**: `http://localhost:8000` (development)  
**API Documentation**: Available at `/docs` and `/redoc` endpoints

---

## 📋 Table of Contents

1. [Authentication](#authentication)
2. [Book Management](#book-management) 
3. [Progress Tracking](#progress-tracking)
4. [Error Handling](#error-handling)
5. [Data Models](#data-models)
6. [Code Examples](#code-examples)

---

## 🔐 Authentication

### JWT Token-based Authentication
All API endpoints (except auth endpoints) require a Bearer token in the Authorization header.

**Header Format**: `Authorization: Bearer <your-jwt-token>`

### Endpoints

#### 1. User Registration
```http
POST /auth/signup
```

**Request Body**:
```json
{
  "email": "user@example.com",
  "password": "your-secure-password"
}
```

**Response (200)**:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**Requirements**:
- Email must be valid format
- Password minimum 8 characters
- Email must be unique

#### 2. User Login
```http
POST /auth/login
```

**Request Body**:
```json
{
  "email": "user@example.com", 
  "password": "your-password"
}
```

**Response (200)**:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...", 
  "token_type": "bearer"
}
```

#### 3. Get Current User Info
```http
GET /auth/me
```

**Headers**: `Authorization: Bearer <token>`

**Response (200)**:
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "created_at": "2025-01-15T10:30:00Z"
}
```

---

## 📚 Book Management

### Book Processing Flow
1. **Upload** → File stored, task queued
2. **Processing** → Text extraction, AI chapter segmentation, TTS generation
3. **Ready** → Book available with chapters and audio

### Endpoints

#### 1. Upload Book
```http
POST /books/upload
```

**Headers**: `Authorization: Bearer <token>`

**Request** (multipart/form-data):
- `file`: Book file (PDF, EPUB, TXT, DOCX)
- `title` (optional): Custom book title

**Response (200)**:
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "File uploaded successfully, processing started"
}
```

**Supported File Types**:
- PDF (.pdf)
- EPUB (.epub) 
- Plain Text (.txt)
- Word Document (.docx)

#### 2. Check Processing Status
```http
GET /books/status/{task_id}
```

**Headers**: `Authorization: Bearer <token>`

**Response (200)**:
```json
{
  "status": "processing",
  "progress": 45,
  "book_id": "550e8400-e29b-41d4-a716-446655440000",
  "error": null
}
```

**Status Values**:
- `queued`: Task waiting to start
- `processing`: Currently being processed  
- `completed`: Book ready for use
- `failed`: Processing failed

#### 3. List User's Books
```http
GET /books?skip=0&limit=20
```

**Headers**: `Authorization: Bearer <token>`

**Query Parameters**:
- `skip` (optional): Number of records to skip (default: 0)
- `limit` (optional): Max records to return (default: 100, max: 100)

**Response (200)**:
```json
{
  "books": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "title": "The Great Gatsby",
      "status": "ready",
      "original_filename": "gatsby.pdf",
      "total_chapters": 9,
      "processed_chapters": 9,
      "created_at": "2025-01-15T10:30:00Z",
      "updated_at": "2025-01-15T11:45:00Z"
    }
  ],
  "total": 1
}
```

#### 4. Get Book Details
```http
GET /books/{book_id}
```

**Headers**: `Authorization: Bearer <token>`

**Response (200)**:
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "The Great Gatsby",
  "status": "ready",
  "original_filename": "gatsby.pdf", 
  "total_chapters": 9,
  "processed_chapters": 9,
  "created_at": "2025-01-15T10:30:00Z",
  "updated_at": "2025-01-15T11:45:00Z",
  "chapters": [
    {
      "id": "660e8400-e29b-41d4-a716-446655440001",
      "number": 1,
      "title": "Chapter 1: In my younger and more vulnerable years",
      "audio_url": "https://supabase.co/storage/v1/object/public/audiobooks/chapter1.mp3",
      "audio_duration_seconds": 1245,
      "created_at": "2025-01-15T11:30:00Z"
    }
  ]
}
```

#### 5. Get Chapter Audio
```http
GET /books/{book_id}/chapters/{chapter_id}/audio
```

**Headers**: `Authorization: Bearer <token>`

**Response (200)**:
```json
{
  "presigned_url": "https://supabase.co/storage/v1/object/sign/audiobooks/chapter1.mp3?token=...",
  "expires_in": 3600
}
```

**Notes**:
- Presigned URL expires in 1 hour (3600 seconds)
- Use this URL directly in audio player
- No additional authentication required for presigned URL

---

## 📊 Progress Tracking

Track user's reading/listening progress through books and chapters.

### Endpoints

#### 1. Update Progress
```http
POST /progress
```

**Headers**: `Authorization: Bearer <token>`

**Request Body**:
```json
{
  "book_id": "550e8400-e29b-41d4-a716-446655440000",
  "chapter_id": "660e8400-e29b-41d4-a716-446655440001", 
  "position_seconds": 123
}
```

**Response (200)**:
```json
{
  "id": "770e8400-e29b-41d4-a716-446655440002",
  "user_id": "880e8400-e29b-41d4-a716-446655440003",
  "book_id": "550e8400-e29b-41d4-a716-446655440000",
  "chapter_id": "660e8400-e29b-41d4-a716-446655440001",
  "position_seconds": 123,
  "updated_at": "2025-01-15T15:30:00Z"
}
```

#### 2. Get Progress
```http
GET /progress/{book_id}
```

**Headers**: `Authorization: Bearer <token>`

**Response (200)**:
```json
{
  "id": "770e8400-e29b-41d4-a716-446655440002",
  "user_id": "880e8400-e29b-41d4-a716-446655440003",
  "book_id": "550e8400-e29b-41d4-a716-446655440000",
  "chapter_id": "660e8400-e29b-41d4-a716-446655440001",
  "position_seconds": 123,
  "updated_at": "2025-01-15T15:30:00Z"
}
```

#### 3. Update Progress Position
```http
PATCH /progress/{book_id}
```

**Headers**: `Authorization: Bearer <token>`

**Request Body**:
```json
{
  "position_seconds": 456
}
```

**Response (200)**:
```json
{
  "id": "770e8400-e29b-41d4-a716-446655440002",
  "user_id": "880e8400-e29b-41d4-a716-446655440003", 
  "book_id": "550e8400-e29b-41d4-a716-446655440000",
  "chapter_id": "660e8400-e29b-41d4-a716-446655440001",
  "position_seconds": 456,
  "updated_at": "2025-01-15T15:35:00Z"
}
```

---

## ⚠️ Error Handling

### HTTP Status Codes
- `200`: Success
- `400`: Bad Request (validation errors)
- `401`: Unauthorized (invalid/missing token)
- `403`: Forbidden (access denied)
- `404`: Not Found
- `422`: Validation Error
- `500`: Internal Server Error

### Error Response Format
```json
{
  "detail": "Error message describing what went wrong"
}
```

### Validation Error Format
```json
{
  "detail": [
    {
      "loc": ["body", "email"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

### Common Error Scenarios

#### Authentication Errors
```json
// Missing token
{
  "detail": "Not authenticated"
}

// Invalid token
{
  "detail": "Could not validate credentials"
}

// Expired token
{
  "detail": "Token has expired"
}
```

#### Book Processing Errors
```json
// Unsupported file type
{
  "detail": "Unsupported file type. Please upload PDF, EPUB, TXT, or DOCX files."
}

// Processing failed
{
  "detail": "Book processing failed: Unable to extract text from file"
}
```

---

## 📊 Data Models

### Book Status Enum
```typescript
enum BookStatus {
  QUEUED = "queued",
  PROCESSING = "processing", 
  READY = "ready",
  FAILED = "failed"
}
```

### Task Status Enum  
```typescript
enum TaskStatus {
  QUEUED = "queued",
  PROCESSING = "processing",
  COMPLETED = "completed", 
  FAILED = "failed"
}
```

---

## 💻 Code Examples

### JavaScript/TypeScript Examples

#### Authentication Setup
```javascript
class ReadCastAPI {
  constructor(baseURL = 'http://localhost:8000') {
    this.baseURL = baseURL;
    this.token = localStorage.getItem('access_token');
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseURL}${endpoint}`;
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    };

    if (this.token) {
      config.headers['Authorization'] = `Bearer ${this.token}`;
    }

    const response = await fetch(url, config);
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    return response.json();
  }

  async signup(email, password) {
    const response = await this.request('/auth/signup', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    
    this.token = response.access_token;
    localStorage.setItem('access_token', this.token);
    return response;
  }

  async login(email, password) {
    const response = await this.request('/auth/login', {
      method: 'POST', 
      body: JSON.stringify({ email, password }),
    });
    
    this.token = response.access_token;
    localStorage.setItem('access_token', this.token);
    return response;
  }
}
```

#### Book Upload with Progress Tracking
```javascript
class BookManager extends ReadCastAPI {
  async uploadBook(file, title = null) {
    const formData = new FormData();
    formData.append('file', file);
    if (title) formData.append('title', title);

    const response = await this.request('/books/upload', {
      method: 'POST',
      headers: {}, // Let browser set Content-Type for FormData
      body: formData,
    });

    return response.task_id;
  }

  async pollTaskStatus(taskId, onProgress) {
    const checkStatus = async () => {
      try {
        const status = await this.request(`/books/status/${taskId}`);
        onProgress(status);

        if (status.status === 'processing') {
          setTimeout(checkStatus, 2000); // Poll every 2 seconds
        } else if (status.status === 'completed') {
          return status.book_id;
        } else if (status.status === 'failed') {
          throw new Error(status.error || 'Processing failed');
        }
      } catch (error) {
        console.error('Error checking task status:', error);
        throw error;
      }
    };

    return checkStatus();
  }

  async getBooks(skip = 0, limit = 20) {
    return this.request(`/books?skip=${skip}&limit=${limit}`);
  }

  async getBookDetails(bookId) {
    return this.request(`/books/${bookId}`);
  }

  async getChapterAudio(bookId, chapterId) {
    return this.request(`/books/${bookId}/chapters/${chapterId}/audio`);
  }
}
```

#### Progress Tracking
```javascript
class ProgressManager extends ReadCastAPI {
  async updateProgress(bookId, chapterId, positionSeconds) {
    return this.request('/progress', {
      method: 'POST',
      body: JSON.stringify({
        book_id: bookId,
        chapter_id: chapterId, 
        position_seconds: positionSeconds,
      }),
    });
  }

  async getProgress(bookId) {
    return this.request(`/progress/${bookId}`);
  }

  async updateProgressPosition(bookId, positionSeconds) {
    return this.request(`/progress/${bookId}`, {
      method: 'PATCH',
      body: JSON.stringify({ position_seconds: positionSeconds }),
    });
  }
}
```

#### Complete Usage Example
```javascript
const api = new BookManager();

// User authentication
try {
  await api.login('user@example.com', 'password123');
  console.log('Logged in successfully');
} catch (error) {
  console.error('Login failed:', error);
}

// Upload and process book
const fileInput = document.getElementById('book-file');
const file = fileInput.files[0];

try {
  const taskId = await api.uploadBook(file, 'My Book Title');
  console.log('Book uploaded, processing started');

  const bookId = await api.pollTaskStatus(taskId, (status) => {
    console.log(`Processing: ${status.progress}%`);
    // Update UI progress bar
    updateProgressBar(status.progress);
  });

  console.log('Book ready!', bookId);
  
  // Get book details
  const bookDetails = await api.getBookDetails(bookId);
  console.log('Book details:', bookDetails);
  
  // Play first chapter
  const audioResponse = await api.getChapterAudio(bookId, bookDetails.chapters[0].id);
  const audioPlayer = document.getElementById('audio-player');
  audioPlayer.src = audioResponse.presigned_url;

} catch (error) {
  console.error('Error:', error);
}
```

### React Hook Example
```javascript
import { useState, useEffect } from 'react';

function useReadCast() {
  const [api] = useState(() => new BookManager());
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    // Check if user is logged in
    if (api.token) {
      api.request('/auth/me')
        .then(setUser)
        .catch(() => {
          // Token expired, clear it
          localStorage.removeItem('access_token');
          api.token = null;
        });
    }
  }, [api]);

  const login = async (email, password) => {
    setLoading(true);
    try {
      await api.login(email, password);
      const userInfo = await api.request('/auth/me');
      setUser(userInfo);
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    localStorage.removeItem('access_token');
    api.token = null;
    setUser(null);
  };

  return { api, user, login, logout, loading };
}
```

---

## 🚀 Development Tips

### 1. File Upload Best Practices
- Show upload progress with a progress bar
- Validate file types on frontend before upload
- Handle large file uploads gracefully 
- Provide clear error messages for unsupported files

### 2. Task Status Polling
- Poll every 2-3 seconds during processing
- Show progress percentage to users
- Handle network errors gracefully
- Stop polling when task completes or fails

### 3. Audio Playback
- Use presigned URLs directly in audio elements
- Handle URL expiration (1 hour) by requesting new URLs
- Implement progress tracking during playback
- Save position frequently for seamless resume

### 4. State Management
- Store JWT tokens securely
- Handle token expiration gracefully
- Cache book lists and details appropriately
- Sync progress across devices

### 5. Error Handling
- Implement retry logic for transient errors
- Show user-friendly error messages
- Log errors for debugging
- Handle offline scenarios

---

## 🔗 Additional Resources

- **API Documentation**: `http://localhost:8000/docs`
- **Interactive API**: `http://localhost:8000/redoc`
- **Health Check**: `http://localhost:8000/health`
- **Database Structure**: See `DATABASE_STRUCTURE.md`

---

This guide provides everything needed to integrate with the ReadCast backend API. For additional questions or issues, refer to the interactive API documentation or contact the development team.
