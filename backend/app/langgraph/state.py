"""
LangGraph agent state.

This TypedDict is the single source of truth that flows through every node
in the graph. Each node reads what it needs and returns a partial dict that
LangGraph merges into the running state (per the reducers defined below).
"""
import operator
from typing import Annotated, Any, Literal, TypedDict

Intent = Literal[
    "log_interaction",
    "edit_interaction",
    "lookup_history",
    "schedule_followup",
    "generate_insights",
    "general_chat",
]


def _merge_dict(current: dict, update: dict) -> dict:
    """Reducer: shallow-merge dicts so nodes can patch individual keys."""
    merged = dict(current or {})
    merged.update(update or {})
    return merged


class AgentState(TypedDict, total=False):
    # --- Identity / session ---
    session_id: str
    user_message: str

    # --- Conversation History ---
    # List of {"role": "user"|"assistant"|"tool", "content": str}
    conversation_history: Annotated[list[dict], operator.add]

    # --- Intent & tool routing ---
    intent: Intent | None
    selected_tool: str | None

    # --- Current Form State ---
    # Mirrors the frontend form shape; progressively populated by tools.
    form_state: Annotated[dict[str, Any], _merge_dict]

    # --- Current HCP / Interaction (DB identifiers + snapshot) ---
    current_hcp_id: str | None
    current_hcp: Annotated[dict[str, Any], _merge_dict]
    current_interaction_id: str | None
    current_interaction: Annotated[dict[str, Any], _merge_dict]

    # --- Pending Changes ---
    # Fields proposed by a tool but not yet committed to the DB (used by
    # EditInteraction so the user can review before save, mirroring the
    # manual-form review step).
    pending_changes: Annotated[dict[str, Any], _merge_dict]

    # --- Validation ---
    validation_errors: Annotated[list[str], operator.add]
    is_valid: bool

    # --- Tool Outputs ---
    tool_outputs: Annotated[list[dict], operator.add]

    # --- Extraction metadata ---
    ai_confidence: float | None

    # --- Final response to return to the client ---
    assistant_reply: str | None
