"""AI IT Helpdesk Chatbot endpoints backed by Groq Llama + PostgreSQL/SQLite persistence."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import get_current_user
from app.models import ChatMessage, ChatSession, User, utc_now
from app.schemas import (
    ChatMessageRequest,
    ChatMessageResponse,
    ChatReplyResponse,
    ChatSessionDetailResponse,
    ChatSessionSummaryResponse,
)
from app.services.ai_service import generate_ai_reply

router = APIRouter(prefix="/api/chat", tags=["AI Chatbot"])


def _generate_session_title(message: str) -> str:
    """Create a concise chat session title from the user's first message."""
    cleaned = " ".join(message.strip().split())
    if len(cleaned) <= 52:
        return cleaned
    return cleaned[:49].rstrip() + "..."


@router.get("/sessions", response_model=list[ChatSessionSummaryResponse])
def list_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChatSessionSummaryResponse]:
    """List all chat sessions belonging to the authenticated user."""
    sessions = (
        db.query(ChatSession)
        .options(joinedload(ChatSession.messages))
        .filter(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.updated_at.desc())
        .all()
    )
    return [
        ChatSessionSummaryResponse(
            id=s.id,
            title=s.title,
            message_count=len(s.messages),
            created_at=s.created_at,
            updated_at=s.updated_at,
        )
        for s in sessions
    ]


@router.get("/sessions/{session_id}", response_model=ChatSessionDetailResponse)
def get_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatSessionDetailResponse:
    """Fetch a single chat session with its full message history."""
    session = (
        db.query(ChatSession)
        .options(joinedload(ChatSession.messages))
        .filter(ChatSession.id == session_id)
        .first()
    )
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")
    if session.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this chat session.",
        )

    return ChatSessionDetailResponse(
        id=session.id,
        title=session.title,
        created_at=session.created_at,
        updated_at=session.updated_at,
        messages=[ChatMessageResponse.model_validate(m) for m in session.messages],
    )


@router.post("/message", response_model=ChatReplyResponse)
def send_message(
    payload: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatReplyResponse:
    """Send a message to the AI IT helpdesk chatbot and persist both turns."""
    session: ChatSession | None = None

    if payload.session_id is not None:
        session = (
            db.query(ChatSession)
            .options(joinedload(ChatSession.messages))
            .filter(ChatSession.id == payload.session_id)
            .first()
        )
        if session is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")
        if session.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot post to another user's chat session.",
            )
    else:
        session = ChatSession(
            user_id=current_user.id,
            title=_generate_session_title(payload.message),
        )
        db.add(session)
        db.flush()

    user_msg = ChatMessage(
        session_id=session.id,
        role="user",
        content=payload.message.strip(),
    )
    db.add(user_msg)
    db.flush()

    # Reload ordered conversation history to provide context to Groq Llama.
    history_rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session.id)
        .order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc())
        .all()
    )
    history_payload = [{"role": row.role, "content": row.content} for row in history_rows]

    ai_reply = generate_ai_reply(history_payload)

    assistant_msg = ChatMessage(
        session_id=session.id,
        role="assistant",
        content=ai_reply.content,
        ai_mode=ai_reply.ai_mode,
        should_escalate=ai_reply.should_escalate,
        suggested_category=ai_reply.suggested_category,
        suggested_priority=ai_reply.suggested_priority,
        suggested_title=ai_reply.suggested_title,
    )
    session.updated_at = utc_now()
    db.add(assistant_msg)
    db.commit()
    db.refresh(user_msg)
    db.refresh(assistant_msg)
    db.refresh(session)

    return ChatReplyResponse(
        session_id=session.id,
        session_title=session.title,
        user_message=ChatMessageResponse.model_validate(user_msg),
        assistant_message=ChatMessageResponse.model_validate(assistant_msg),
    )


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a chat session owned by the current user."""
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")
    if session.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this chat session.",
        )

    db.delete(session)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
