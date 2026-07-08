"""
Chat endpoint — the only place FastAPI touches the LangGraph agent, and it
does so purely by delegation. No prompts or AI logic here.
"""
import uuid as uuid_lib

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.crud import crud_interaction
from app.database import get_db
from app.langgraph.agent import run_agent
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.interaction import InteractionRead

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    result = run_agent(
        db=db,
        session_id=payload.session_id,
        user_message=payload.message,
        current_interaction_id=str(payload.current_interaction_id)
        if payload.current_interaction_id
        else None,
        current_hcp_id=str(payload.current_hcp_id) if payload.current_hcp_id else None,
    )

    interaction_read = None
    current_interaction_id = result.get("current_interaction_id")
    if current_interaction_id:
        interaction = crud_interaction.get(db, uuid_lib.UUID(current_interaction_id))
        if interaction:
            interaction_read = InteractionRead.model_validate(interaction)

    return ChatResponse(
        session_id=payload.session_id,
        reply=result["reply"],
        intent=result.get("intent"),
        tools_used=result.get("tools_used", []),
        form_patch=result.get("form_patch"),
        interaction=interaction_read,
        confidence=result.get("confidence"),
        validation_errors=result.get("validation_errors", []),
    )
