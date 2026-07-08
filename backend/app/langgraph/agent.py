"""
Public entry point for invoking the LangGraph agent from FastAPI.

This module is intentionally the ONLY bridge between app/api and the
LangGraph internals — routes call `run_agent(...)` and get back a plain
dict shaped for ChatResponse; they never touch prompts, tools, or graph
state directly.
"""
import logging
import uuid as uuid_lib
from typing import Any

from sqlalchemy.orm import Session

from app.crud import crud_chat, crud_interaction
from app.database import SessionLocal
from app.langgraph.graph import build_graph
from app.langgraph.state import AgentState

logger = logging.getLogger(__name__)

# Compiled once at import time; graph nodes open their own short-lived
# sessions via SessionLocal for tool execution.
_compiled_graph = build_graph(db_factory=SessionLocal)


def _summarize_tool_output(output: Any) -> str:
    """Best-effort human-readable one-liner for a tool's raw output, used in
    ToolCallTrace.output_summary. Handles both the expected dict shape and
    any unexpected type defensively."""
    if not isinstance(output, dict):
        return str(output)[:200]
    if output.get("error"):
        return str(output["error"])[:200]
    if output.get("summary"):
        return str(output["summary"])[:200]
    return "Completed successfully"


def run_agent(
    db: Session,
    session_id: str,
    user_message: str,
    current_interaction_id: str | None = None,
    current_hcp_id: str | None = None,
) -> dict[str, Any]:
    """
    Runs one turn of the LangGraph agent and persists both the user message
    and the assistant's reply to chat history.

    Returns a dict with keys matching app.schemas.chat.ChatResponse (minus
    session_id, which the caller already has).
    """
    crud_chat.add_message(db, session_id=session_id, role="user", content=user_message)

    history_rows = crud_chat.get_history(db, session_id=session_id, limit=20)
    conversation_history = [
        {"role": row.role, "content": row.content} for row in history_rows
    ]

    # Pull minimal current-interaction context if provided, so intent
    # detection and EditInteraction have something to anchor to.
    current_interaction_snapshot: dict = {}
    current_hcp_snapshot: dict = {}
    if current_interaction_id:
        interaction = crud_interaction.get(db, uuid_lib.UUID(current_interaction_id))
        if interaction:
            current_interaction_snapshot = {
                "id": str(interaction.id),
                "meeting_date": interaction.meeting_date.isoformat(),
                "interaction_type": interaction.interaction_type.value,
                "sentiment": interaction.sentiment.value if interaction.sentiment else None,
                "summary": interaction.summary,
            }
            if interaction.hcp:
                current_hcp_snapshot = {
                    "id": str(interaction.hcp.id),
                    "name": interaction.hcp.name,
                    "specialty": interaction.hcp.specialty,
                    "hospital": interaction.hcp.hospital,
                    "city": interaction.hcp.city,
                }

    initial_state: AgentState = {
        "session_id": session_id,
        "user_message": user_message,
        "conversation_history": conversation_history,
        "form_state": {},
        "current_hcp_id": current_hcp_id or current_hcp_snapshot.get("id"),
        "current_hcp": current_hcp_snapshot,
        "current_interaction_id": current_interaction_id,
        "current_interaction": current_interaction_snapshot,
        "pending_changes": {},
        "validation_errors": [],
        "tool_outputs": [],
    }

    final_state = _compiled_graph.invoke(initial_state)

    assistant_reply = final_state.get("assistant_reply") or ""
    crud_chat.add_message(
        db,
        session_id=session_id,
        role="assistant",
        content=assistant_reply,
        tool_name=final_state.get("selected_tool"),
    )

    tools_used = []
    for record in final_state.get("tool_outputs", []):
        tool_name = record.get("tool")
        if not tool_name:
            continue
        tools_used.append(
            {
                "tool_name": tool_name,
                "input_summary": user_message[:120],
                "output_summary": _summarize_tool_output(record.get("output")),
            }
        )

    form_state = final_state.get("form_state", {})

    return {
        "reply": assistant_reply,
        "intent": final_state.get("intent"),
        "tools_used": tools_used,
        "form_patch": form_state if form_state else None,
        "confidence": final_state.get("ai_confidence"),
        "validation_errors": final_state.get("validation_errors", []),
        "current_interaction_id": final_state.get("current_interaction_id"),
        "current_hcp_id": final_state.get("current_hcp_id"),
    }
