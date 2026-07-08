"""
Pydantic schemas for the /chat endpoint (LangGraph agent interface).
"""
import datetime as dt
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.interaction import InteractionRead


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Client-generated conversation/session id")
    message: str = Field(..., min_length=1)
    # Optional context so the agent knows which record is being discussed/edited
    current_interaction_id: uuid.UUID | None = None
    current_hcp_id: uuid.UUID | None = None


class ToolCallTrace(BaseModel):
    """Exposes which tool(s) the LangGraph agent invoked, for UI transparency."""

    tool_name: str
    input_summary: str | None = None
    output_summary: str | None = None


class FormPatch(BaseModel):
    """
    Structured patch the frontend applies to the interaction form after
    the agent runs LogInteraction / EditInteraction. Mirrors InteractionUpdate
    plus HCP identification fields, all optional (only changed fields are set).
    """

    id: str | None = None  # newly created/updated interaction id, if any
    hcp_name: str | None = None
    hcp_specialty: str | None = None
    hcp_hospital: str | None = None
    hcp_city: str | None = None
    interaction_type: str | None = None
    meeting_date: str | None = None
    duration_minutes: int | None = None
    products: list[str] | None = None
    samples_shared: list[str] | None = None
    brochures_shared: list[str] | None = None
    competitor_mentioned: str | None = None
    sentiment: str | None = None
    summary: str | None = None
    notes: str | None = None
    followup_date: str | None = None


class ChatResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    session_id: str
    reply: str
    intent: str | None = None
    tools_used: list[ToolCallTrace] = []
    form_patch: FormPatch | None = None
    interaction: InteractionRead | None = None
    confidence: float | None = None
    validation_errors: list[str] = []
    created_at: dt.datetime = Field(default_factory=lambda: dt.datetime.now(dt.timezone.utc))


class ChatMessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: str
    role: str
    content: str
    tool_name: str | None = None
    created_at: dt.datetime
