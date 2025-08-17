# ReadCast Database Structure Documentation

## 📊 Database Overview

**Database Type**: PostgreSQL 17.4  
**Hosting**: Supabase  
**Connection**: Pooled connection via Supabase  
**Schema**: `public`  
**Extensions**: `uuid-ossp` (for UUID generation)

---

## 🗂️ Tables Structure

### 1. USERS Table
**Purpose**: Store user account information

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

**Columns:**
- `id` - Primary key, auto-generated UUID
- `email` - User's email address (unique)
- `password_hash` - Bcrypt hashed password
- `created_at` - Account creation timestamp
- `updated_at` - Last update timestamp

**Indexes:**
- `ix_users_id` (Primary)
- `ix_users_email` (Unique)
- `ix_users_created_at`

---

### 2. BOOKS Table
**Purpose**: Store book metadata and processing status

```sql
CREATE TABLE books (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(500) NOT NULL,
    original_file_url TEXT,
    status VARCHAR(50) DEFAULT 'queued' CHECK (status IN ('queued', 'processing', 'ready', 'failed')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

**Columns:**
- `id` - Primary key, auto-generated UUID
- `user_id` - Foreign key to users table
- `title` - Book title
- `original_file_url` - URL to uploaded book file in storage
- `status` - Processing status (queued, processing, ready, failed)
- `created_at` - Book upload timestamp
- `updated_at` - Last update timestamp

**Indexes:**
- `ix_books_id` (Primary)
- `ix_books_user_id` (Foreign key)
- `ix_books_status`
- `ix_books_created_at`
- `idx_books_user_status` (Composite: user_id, status)

**Constraints:**
- Status must be one of: 'queued', 'processing', 'ready', 'failed'
- Cascade delete when user is deleted

---

### 3. CHAPTERS Table
**Purpose**: Store individual book chapters and their content

```sql
CREATE TABLE chapters (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    book_id UUID NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    number INTEGER NOT NULL,
    title VARCHAR(500),
    text_content TEXT,
    audio_url TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(book_id, number)
);
```

**Columns:**
- `id` - Primary key, auto-generated UUID
- `book_id` - Foreign key to books table
- `number` - Chapter number within the book
- `title` - Chapter title
- `text_content` - Full text content of the chapter
- `audio_url` - URL to generated audio file in storage
- `created_at` - Chapter creation timestamp
- `updated_at` - Last update timestamp

**Indexes:**
- `ix_chapters_id` (Primary)
- `ix_chapters_book_id` (Foreign key)
- `ix_chapters_number` (Composite: book_id, number)
- `idx_chapters_book_number` (Performance)

**Constraints:**
- Unique combination of book_id and number
- Cascade delete when book is deleted

---

### 4. TASKS Table
**Purpose**: Track background processing tasks (Celery jobs)

```sql
CREATE TABLE tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    book_id UUID NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    celery_task_id VARCHAR(255),
    status VARCHAR(50) DEFAULT 'queued' CHECK (status IN ('queued', 'processing', 'completed', 'failed')),
    progress INTEGER DEFAULT 0 CHECK (progress >= 0 AND progress <= 100),
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

**Columns:**
- `id` - Primary key, auto-generated UUID
- `book_id` - Foreign key to books table
- `celery_task_id` - Celery task identifier
- `status` - Task status (queued, processing, completed, failed)
- `progress` - Processing progress percentage (0-100)
- `error_message` - Error details if task failed
- `created_at` - Task creation timestamp
- `updated_at` - Last update timestamp

**Indexes:**
- `ix_tasks_id` (Primary)
- `ix_tasks_book_id` (Foreign key)
- `ix_tasks_celery_task_id`
- `ix_tasks_status`
- `ix_tasks_created_at`
- `idx_tasks_book_status` (Composite: book_id, status)

**Constraints:**
- Status must be one of: 'queued', 'processing', 'completed', 'failed'
- Progress must be between 0 and 100
- Cascade delete when book is deleted

---

### 5. PROGRESS Table
**Purpose**: Track user reading progress for each book

```sql
CREATE TABLE progress (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    book_id UUID NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    chapter_id UUID REFERENCES chapters(id) ON DELETE CASCADE,
    position_seconds INTEGER DEFAULT 0 CHECK (position_seconds >= 0),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, book_id)
);
```

**Columns:**
- `id` - Primary key, auto-generated UUID
- `user_id` - Foreign key to users table
- `book_id` - Foreign key to books table
- `chapter_id` - Foreign key to chapters table (current chapter)
- `position_seconds` - Current position in seconds within the chapter
- `updated_at` - Last update timestamp

**Indexes:**
- `ix_progress_id` (Primary)
- `ix_progress_user_id` (Foreign key)
- `ix_progress_book_id` (Foreign key)
- `ix_progress_chapter_id` (Foreign key)
- `ix_progress_updated_at`
- `idx_progress_user_book` (Composite: user_id, book_id)

**Constraints:**
- Unique combination of user_id and book_id (one progress per user per book)
- Position must be >= 0
- Cascade delete when user, book, or chapter is deleted

---

## 🔗 Relationships

### Entity-Relationship Diagram (Text)
```
USERS (1) ──→ (N) BOOKS
  │                 │
  │                 └─→ (N) CHAPTERS
  │                 │
  │                 └─→ (N) TASKS
  │
  └─────→ (N) PROGRESS ←──── (N) BOOKS
              │
              └─→ (1) CHAPTERS
```

### Relationship Details:
1. **Users → Books**: One user can have many books (1:N)
2. **Books → Chapters**: One book can have many chapters (1:N)
3. **Books → Tasks**: One book can have many processing tasks (1:N)
4. **Users → Progress**: One user can have many progress records (1:N)
5. **Books → Progress**: One book can have many progress records (1:N)
6. **Chapters → Progress**: One chapter can be referenced by many progress records (1:N)

---

## 🔧 Database Features

### Automatic Timestamps
All tables have automatic timestamp management:
```sql
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS 
$func$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$func$ language 'plpgsql';
```

**Triggers Applied To:**
- `users` table
- `books` table  
- `chapters` table
- `tasks` table
- `progress` table

### UUID Generation
All primary keys use UUID v4 for better security and distributed system compatibility:
```sql
id UUID PRIMARY KEY DEFAULT uuid_generate_v4()
```

### Cascade Deletes
- Delete user → deletes all their books, progress records
- Delete book → deletes all chapters, tasks, progress records
- Delete chapter → updates progress records to NULL

---

## 📈 Performance Optimizations

### Primary Indexes
- All tables have primary key indexes on `id`
- Foreign keys have dedicated indexes
- Frequently queried columns have individual indexes

### Composite Indexes
- `idx_books_user_status` - For filtering user's books by status
- `idx_chapters_book_number` - For ordered chapter retrieval
- `idx_progress_user_book` - For user progress queries
- `idx_tasks_book_status` - For task status monitoring

### Partial Indexes
- `idx_books_active` - Only indexes books being processed
- `idx_tasks_active` - Only indexes active tasks

---

## 🔒 Security & Constraints

### Data Integrity
- **Email uniqueness** - No duplicate user emails
- **Chapter ordering** - Unique chapter numbers per book
- **Progress tracking** - One progress record per user per book
- **Status validation** - Enum-like constraints on status fields
- **Progress bounds** - Progress percentage between 0-100
- **Position validation** - Audio position must be non-negative

### Foreign Key Constraints
- All relationships enforced at database level
- Cascade deletes prevent orphaned records
- Referential integrity maintained

---

## 📊 Current Database Statistics

**Live Data (as of testing):**
- **Users**: 6 records
- **Books**: 2 records
- **Chapters**: 8 records
- **Tasks**: 1 record
- **Progress**: 1 record

**Storage Estimates:**
- **Small dataset** (~1000 users): ~50MB
- **Medium dataset** (~10,000 users): ~500MB
- **Large dataset** (~100,000 users): ~5GB

---

## 🔄 Common Queries

### User Authentication
```sql
SELECT id, email, password_hash 
FROM users 
WHERE email = $1;
```

### User's Books
```sql
SELECT b.*, COUNT(c.id) as chapter_count 
FROM books b 
LEFT JOIN chapters c ON b.id = c.book_id 
WHERE b.user_id = $1 
GROUP BY b.id 
ORDER BY b.created_at DESC;
```

### Book Chapters
```sql
SELECT * FROM chapters 
WHERE book_id = $1 
ORDER BY number ASC;
```

### User Progress
```sql
SELECT p.*, b.title as book_title, c.title as chapter_title 
FROM progress p 
JOIN books b ON p.book_id = b.id 
LEFT JOIN chapters c ON p.chapter_id = c.id 
WHERE p.user_id = $1 AND p.book_id = $2;
```

### Task Status
```sql
SELECT * FROM tasks 
WHERE book_id = $1 
ORDER BY created_at DESC;
```

---

## 🚀 Future Considerations

### Potential Extensions
1. **Bookmarks Table** - Multiple bookmarks per book
2. **Reviews Table** - User reviews and ratings
3. **Categories Table** - Book categorization
4. **Sharing Table** - Share books between users
5. **Analytics Table** - Usage statistics and metrics

### Scalability Preparations
- **Partitioning**: Consider partitioning large tables by date
- **Archiving**: Archive old completed tasks and inactive users
- **Read Replicas**: For read-heavy workloads
- **Caching**: Redis for frequently accessed data

---

*Last Updated: August 17, 2025*  
*Database Version: PostgreSQL 17.4 on Supabase*
