# Backend Prompt – AI Audiobook Platform

You are building the backend of an AI-powered Audiobook Platform.

---

## Tech Stack (must use)
- **FastAPI** (Python, async) – REST API layer
- **PostgreSQL** – primary database (SQLAlchemy + Alembic migrations)
- **Redis** – task queue broker
- **Celery** – background tasks (splitting, AI calls, TTS)
- **S3-compatible object storage** (AWS S3, MinIO, Supabase) – for audio & uploaded files
- **OpenAI API** – for AI-based chapter segmentation & summarization
- **TTS engine** – OpenAI TTS, Coqui TTS, or custom model
- **JWT Authentication** – PyJWT or FastAPI JWT Auth

## Folder Structure
backend/
  app/
    main.py               # FastAPI entrypoint
    config.py             # settings/env
    db.py                 # DB connection
    models.py             # SQLAlchemy models
    schemas.py            # Pydantic DTOs
    auth/
      routes.py           # signup/login
      utils.py
    books/
      routes.py           # book endpoints
      service.py          # business logic
      tasks.py            # Celery workers
      ai.py               # OpenAI segmentation/summarization
    progress/
      routes.py
    workers/
      celery_worker.py    # worker runner
  migrations/             # alembic
.env

## API Contract

### Auth
- `POST /auth/signup` → `{ email, password }` → `{ token }`
- `POST /auth/login` → `{ email, password }` → `{ token }`

### Book Upload & Processing
- `POST /books/upload` (multipart: `title?, file`)  
  → store file → enqueue Celery task → return `{ task_id }`

- `GET /status/{task_id}`  
  → `{ status: queued|processing|ready|failed, progress?, book_id?, error? }`

- `GET /books`  
  → list user’s books

- `GET /books/{book_id}`  
  → metadata + chapter list

- `GET /books/{book_id}/chapters/{chapter_id}/audio`  
  → `{ presigned_url }`

### Progress Tracking
- `POST /progress` → `{ book_id, chapter_id, position_seconds }`
- `GET /progress/{book_id}` → `{ chapter_id, position_seconds }`


## End-to-End Processing Flow

1. **Upload**
   - User uploads book file → stored in S3
   - DB row created with `status="queued"`
   - Celery task triggered

2. **Preprocessing**
   - Extract raw text from PDF/EPUB/TXT
   - Clean text (remove headers, page numbers)

3. **Chapter Segmentation**
   - Hybrid approach:
     - **Heuristics**: detect keywords ("Chapter", "Part", "Section")
     - **AI segmentation**: use OpenAI model to predict boundaries
     - Memory: maintain context of previous/next section → avoids splitting in middle of scene
   - If book has *no chapters* → AI auto-generates logical chapter boundaries

4. **TTS Conversion**
   - For each chapter:
     - Generate audio (OpenAI TTS / Coqui)
     - Save audio file → upload to S3
     - DB updated with chapter audio path

5. **Completion**
   - Once all chapters done:
     - Update book `status="ready"`
     - Notify frontend via polling (`/status/{task_id}`)


## Database Schema (simplified)

users
- id (uuid, pk)
- email (unique)
- password_hash
- created_at

books
- id (uuid, pk)
- user_id (fk → users.id)
- title
- original_file_url
- status (queued|processing|ready|failed)
- created_at

chapters
- id (uuid, pk)
- book_id (fk → books.id)
- number (int)
- title
- text_content
- audio_url
- created_at

tasks
- id (uuid, pk)
- book_id (fk)
- status
- progress
- error_message

progress
- id (uuid, pk)
- user_id
- book_id
- chapter_id
- position_seconds
- updated_at


## Robustness & Scaling

- **Retry logic**: Celery retries failed tasks
- **Chunked TTS**: long chapters split into smaller segments, rejoined
- **Monitoring**: Prometheus + Grafana (optional)
- **Horizontal scaling**: multiple Celery workers
- **Presigned URLs**: secure temporary access to audio files
- **AI memory**: chapter segmentation model keeps rolling context → ensures boundaries respect narrative flow
