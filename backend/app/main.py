"""Main FastAPI application entry point for NexDesk AI."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import Base, engine
from app.routers import admin, auth, chat, tickets

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure tables exist on startup for smooth local SQLite demos.
    In production PostgreSQL (Neon), run `alembic upgrade head` before starting.
    """
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="NexDesk AI API",
    description="AI-Powered IT Helpdesk & Support Management System built with FastAPI, PostgreSQL, and Groq Llama.",
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS so the React frontend (Vercel or localhost:5173) can call the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Catch unexpected server errors and return clean JSON without leaking stack traces."""
    logger.exception("Unhandled server error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal server error occurred. Please try again later."},
    )


@app.get("/", tags=["Health"])
def root() -> dict[str, str]:
    """Welcome endpoint."""
    return {
        "name": settings.APP_NAME,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/api/health", tags=["Health"])
def health_check() -> dict[str, str | bool]:
    """Health check endpoint used by Render and monitoring tools."""
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "ai_provider": "groq" if bool(settings.GROQ_API_KEY.strip()) else "fallback",
        "ai_model": settings.GROQ_MODEL,
    }


# Register modular API routers
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(tickets.router)
app.include_router(admin.router)
