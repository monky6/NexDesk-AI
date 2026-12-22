"""Database connection and SQLAlchemy session management.

FastAPI injects `get_db()` into route handlers using `Depends(get_db)`.
Each HTTP request gets its own database session which is automatically closed
after the response finishes — preventing leaked connections.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.config import settings

db_url = settings.normalized_database_url

# SQLite needs `check_same_thread=False` when used with FastAPI's thread pool.
connect_args = {"check_same_thread": False} if db_url.startswith("sqlite") else {}

engine = create_engine(
    db_url,
    connect_args=connect_args,
    # Helps prevent "SSL connection has been closed unexpectedly" with Neon serverless Postgres.
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """Provide a transactional SQLAlchemy session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
