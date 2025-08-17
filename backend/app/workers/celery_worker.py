from celery import Celery

from app.config import celery_config

# Create Celery app
celery_worker = Celery("readcast_worker")
celery_worker.config_from_object(celery_config)

# Import tasks to register them
from app.books.tasks import process_book_task, segment_chapters_task, generate_audio_task

if __name__ == "__main__":
    celery_worker.start()
