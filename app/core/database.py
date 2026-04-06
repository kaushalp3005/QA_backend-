# File: database.py
# Path: backend/app/core/database.py

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

# Updated engine configuration for better threading support
# Reduced pool size to prevent exhausting RDS connection slots
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=5,            # Reduced to prevent connection exhaustion
    max_overflow=10,        # Reduced to prevent connection exhaustion
    pool_recycle=3600,      # Recycle connections every hour
    pool_timeout=30,        # Timeout for getting connection from pool
    connect_args={
        # Add connection options for better stability
        "options": "-c timezone=utc"
    } if "postgresql" in settings.DATABASE_URL else {},
    echo=False  # Set to True for SQL debugging
)

# Updated SessionLocal with threading fixes
SessionLocal = sessionmaker(
    bind=engine, 
    autocommit=False, 
    autoflush=False,
    expire_on_commit=False  # IMPORTANT: Prevents threading issues
)

def get_db():
    """
    Dependency function for FastAPI endpoints.
    Creates a new database session for each request.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        db.rollback()
        raise
    finally:
        db.close()

# Additional utility function for thread-safe database access
def get_thread_db():
    """
    Create a thread-safe database session for background tasks.
    Use this in print queue processing and other threaded operations.
    """
    return SessionLocal()