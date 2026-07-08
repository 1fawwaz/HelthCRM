"""
CRUD operations for ChatMessage (conversation history persistence).
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chat_message import ChatMessage


def add_message(
    db: Session,
    session_id: str,
    role: str,
    content: str,
    tool_name: str | None = None,
    extra_data: dict | None = None,
) -> ChatMessage:
    msg = ChatMessage(
        session_id=session_id,
        role=role,
        content=content,
        tool_name=tool_name,
        extra_data=extra_data,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg


def get_history(db: Session, session_id: str, limit: int = 50) -> list[ChatMessage]:
    stmt = (
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .limit(limit)
    )
    return list(db.execute(stmt).scalars().all())
