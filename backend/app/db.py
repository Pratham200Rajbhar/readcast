from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings

# Create SQLAlchemy engine
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    echo=settings.DEBUG,
)

# Create SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create Base class for models
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    Dependency that provides a database session.
    
    Yields:
        Session: SQLAlchemy database session
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_context() -> Generator[Session, None, None]:
    """
    Context manager for database session.
    
    Yields:
        Session: SQLAlchemy database session
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """Create all tables in the database."""
    from app.models import Base
    Base.metadata.create_all(bind=engine)


def drop_tables():
    """Drop all tables in the database."""
    from app.models import Base
    Base.metadata.drop_all(bind=engine)


# Database utilities
class DatabaseManager:
    """Database manager for common operations."""
    
    @staticmethod
    def create_all_tables():
        """Create all tables."""
        create_tables()
    
    @staticmethod
    def drop_all_tables():
        """Drop all tables."""
        drop_tables()
    
    @staticmethod
    def reset_database():
        """Reset the database by dropping and creating all tables."""
        drop_tables()
        create_tables()
    
    @staticmethod
    def check_connection() -> bool:
        """Check if database connection is working."""
        try:
            with engine.connect() as connection:
                from sqlalchemy import text
                connection.execute(text("SELECT 1"))
                return True
        except Exception as e:
            print(f"Database connection failed: {e}")
            return False


# Create database manager instance
db_manager = DatabaseManager()
