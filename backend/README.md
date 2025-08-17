# ReadCast Backend

AI-powered Audiobook Platform Backend built with FastAPI.

## Features

- **FastAPI** REST API with async support
- **PostgreSQL** database with SQLAlchemy ORM
- **JWT Authentication** for secure user management
- **Celery** background tasks for book processing
- **Redis** task queue and caching
- **AI-powered chapter segmentation** using OpenAI
- **Text-to-Speech** audio generation
- **Supabase Storage** for files and audio
- **Alembic** database migrations

## Quick Start

### Prerequisites

- Python 3.9+
- PostgreSQL (or use Supabase hosted PostgreSQL)
- Redis
- Supabase account with Storage enabled
- OpenAI API key

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd ReadCast/backend
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

5. Set up database:
```bash
# Create database
createdb readcast

# Run migrations
alembic upgrade head
```

6. Start Redis (required for Celery):
```bash
redis-server
```

### Running the Application

1. Start the FastAPI server:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

2. Start Celery worker (in another terminal):
```bash
celery -A app.workers.celery_worker worker --loglevel=info
```

3. (Optional) Start Celery monitoring:
```bash
celery -A app.workers.celery_worker flower
```

## API Documentation

Once running, visit:
- API Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health Check: http://localhost:8000/health

## API Endpoints

### Authentication
- `POST /auth/signup` - Create user account
- `POST /auth/login` - Login user
- `GET /auth/me` - Get current user info

### Books
- `POST /books/upload` - Upload book file
- `GET /books/status/{task_id}` - Check processing status
- `GET /books` - List user's books
- `GET /books/{book_id}` - Get book details
- `GET /books/{book_id}/chapters/{chapter_id}/audio` - Get chapter audio

### Progress
- `POST /progress` - Update reading progress
- `GET /progress/{book_id}` - Get reading progress
- `PATCH /progress/{book_id}` - Update progress position

## Architecture

### Processing Flow

1. **Upload**: User uploads book file → stored in Supabase Storage
2. **Text Extraction**: Extract text from PDF/EPUB/TXT/DOCX
3. **Chapter Segmentation**: AI + heuristics detect chapter boundaries
4. **Audio Generation**: Text-to-speech for each chapter
5. **Storage**: Audio files stored in Supabase Storage with signed URLs

### Database Schema

- `users` - User accounts
- `books` - Book metadata and processing status
- `chapters` - Individual book chapters with text and audio
- `tasks` - Background task tracking
- `progress` - User reading progress

### Background Tasks

Celery handles:
- Book text extraction and processing
- AI chapter segmentation
- TTS audio generation
- File uploads and storage

## Configuration

Key environment variables:

```env
# Database (can use local PostgreSQL or Supabase PostgreSQL)
DATABASE_URL=postgresql://user:pass@localhost:5432/readcast

# Redis
REDIS_URL=redis://localhost:6379/0

# OpenAI
OPENAI_API_KEY=your-api-key

# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-supabase-service-role-key
SUPABASE_STORAGE_BUCKET=readcast-files

# JWT
JWT_SECRET_KEY=your-secret-key
```

### Setting up Supabase

1. Create a Supabase project at [supabase.com](https://supabase.com)
2. Go to Settings → API to find your URL and service role key
3. Create a storage bucket named `readcast-files`:
   - Go to Storage in your Supabase dashboard
   - Create a new bucket called `readcast-files`
   - Set it to public if you want direct access to files
4. Update your `.env` file with the Supabase credentials
5. (Optional) Use Supabase PostgreSQL instead of local PostgreSQL:
   - Go to Settings → Database in your Supabase dashboard
   - Copy the connection string and use it as your `DATABASE_URL`
   - This eliminates the need for a local PostgreSQL installation

#### Quick Setup Script
```bash
# After setting up your .env file, run:
python setup_supabase.py
```

## Development

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Downgrade
alembic downgrade -1
```

### Testing

```bash
# Install test dependencies
pip install pytest pytest-asyncio

# Run tests
pytest
```

### Code Formatting

```bash
# Format code
black app/
isort app/
```

## Deployment

### Docker (Recommended)

1. Build image:
```bash
docker build -t readcast-backend .
```

2. Run with docker-compose:
```bash
docker-compose up -d
```

### Manual Deployment

1. Set up production database and Redis
2. Configure environment variables
3. Install dependencies: `pip install -r requirements.txt`
4. Run migrations: `alembic upgrade head`
5. Start services:
   - API: `gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker`
   - Worker: `celery -A app.workers.celery_worker worker`

## Monitoring

- Health Check: `/health`
- Celery Flower: `http://localhost:5555`
- Logs: Application logs to stdout/stderr

## Security

- JWT tokens for authentication
- CORS middleware configured
- Input validation with Pydantic
- File type validation
- Signed URLs for secure file access

## Scaling

- Horizontal scaling: Multiple API instances behind load balancer
- Celery workers: Scale workers based on queue length
- Database: Read replicas for improved performance
- Storage: CDN for audio file delivery

## Troubleshooting

Common issues:
1. **Database connection**: Check PostgreSQL service and credentials
2. **Celery not processing**: Ensure Redis is running and accessible
3. **File uploads failing**: Verify Supabase credentials and storage bucket setup
4. **AI segmentation errors**: Check OpenAI API key and quota

## License

[Your License Here]
