"""
LangGraph tools for the HCP interaction agent.

Each tool is a plain Python callable (wrapped with @tool for LangChain
compatibility/introspection) that:
  1. Takes structured input plus a DB session,
  2. Talks to the Groq LLM where NLP extraction/reasoning is needed,
  3. Reads/writes PostgreSQL via the CRUD layer,
  4. Returns a plain dict result that the graph nodes fold into AgentState.

Tools never call FastAPI routes directly and FastAPI routes never contain
AI logic — this module is the only place LLM prompts for interaction
processing live (besides prompts.py).
"""
import logging
import uuid
import datetime as dt
from typing import Any

from langchain_core.tools import tool
from sqlalchemy.orm import Session

from app.crud import crud_followup, crud_hcp, crud_interaction
from app.langgraph import prompts
from app.schemas.followup import FollowUpCreate
from app.schemas.interaction import InteractionCreate, InteractionUpdate
from app.services.llm_client import llm_client

logger = logging.getLogger(__name__)

ALLOWED_INTERACTION_TYPES = {"in_person", "virtual", "phone_call", "conference", "email"}
ALLOWED_SENTIMENTS = {"positive", "neutral", "negative"}


# ---------------------------------------------------------------------------
# Tool 1: LogInteraction
# ---------------------------------------------------------------------------
def log_interaction(db: Session, user_message: str, current_date: dt.date | None = None) -> dict[str, Any]:
    """
    Extracts structured interaction data from free text, resolves/creates the
    HCP record, normalizes dates, generates a summary, and persists a new
    Interaction row.
    """
    current_date = current_date or dt.date.today()
    user_prompt = (
        f"Current date (for resolving relative dates like 'today', 'yesterday', "
        f"'last week'): {current_date.isoformat()}\n\n"
        f"Field representative's message:\n\"{user_message}\""
    )
    extracted = llm_client.invoke_json(prompts.EXTRACTION_SYSTEM_PROMPT, user_prompt)

    if not extracted:
        return {
            "success": False,
            "error": "Could not extract structured data from the message.",
            "extracted": {},
        }

    hcp_name = extracted.get("hcp_name")
    if not hcp_name:
        return {
            "success": False,
            "error": "No HCP name could be identified in the message.",
            "extracted": extracted,
        }

    # Resolve or create the HCP
    hcp = crud_hcp.get_or_create(
        db,
        name=hcp_name,
        specialty=extracted.get("hcp_specialty"),
        hospital=extracted.get("hcp_hospital"),
        city=extracted.get("hcp_city"),
    )

    # Normalize/validate enums before persisting
    interaction_type = extracted.get("interaction_type")
    if interaction_type not in ALLOWED_INTERACTION_TYPES:
        interaction_type = "in_person"

    sentiment = extracted.get("sentiment")
    if sentiment not in ALLOWED_SENTIMENTS:
        sentiment = None

    meeting_date_str = extracted.get("meeting_date") or current_date.isoformat()
    try:
        meeting_date = dt.datetime.strptime(meeting_date_str, "%Y-%m-%d").date()
    except ValueError:
        meeting_date = current_date

    followup_date = None
    if extracted.get("followup_date"):
        try:
            followup_date = dt.datetime.strptime(extracted["followup_date"], "%Y-%m-%d").date()
        except ValueError:
            followup_date = None

    interaction_payload = InteractionCreate(
        hcp_id=hcp.id,
        interaction_type=interaction_type,
        meeting_date=meeting_date,
        duration_minutes=extracted.get("duration_minutes"),
        products=extracted.get("products"),
        samples_shared=extracted.get("samples_shared"),
        brochures_shared=extracted.get("brochures_shared"),
        competitor_mentioned=extracted.get("competitor_mentioned"),
        sentiment=sentiment,
        summary=extracted.get("summary"),
        notes=extracted.get("notes"),
        followup_date=followup_date,
        ai_confidence=extracted.get("confidence", 0.7),
        source="ai_chat",
    )
    interaction = crud_interaction.create(db, hcp_id=hcp.id, payload=interaction_payload)

    # If the extraction implied a follow-up, create the reminder too
    if followup_date:
        crud_followup.create(
            db,
            FollowUpCreate(
                interaction_id=interaction.id,
                date=followup_date,
                notes=f"Auto-created from logged interaction with {hcp.name}",
            ),
        )

    return {
        "success": True,
        "hcp": {
            "id": str(hcp.id),
            "name": hcp.name,
            "specialty": hcp.specialty,
            "hospital": hcp.hospital,
            "city": hcp.city,
        },
        "interaction": {
            "id": str(interaction.id),
            "interaction_type": interaction.interaction_type.value,
            "meeting_date": interaction.meeting_date.isoformat(),
            "duration_minutes": interaction.duration_minutes,
            "products": interaction.products,
            "samples_shared": interaction.samples_shared,
            "brochures_shared": interaction.brochures_shared,
            "competitor_mentioned": interaction.competitor_mentioned,
            "sentiment": interaction.sentiment.value if interaction.sentiment else None,
            "summary": interaction.summary,
            "notes": interaction.notes,
            "followup_date": interaction.followup_date.isoformat()
            if interaction.followup_date
            else None,
        },
        "confidence": extracted.get("confidence", 0.7),
    }


# ---------------------------------------------------------------------------
# Tool 2: EditInteraction
# ---------------------------------------------------------------------------
def edit_interaction(
    db: Session, user_message: str, interaction_id: str
) -> dict[str, Any]:
    """
    Applies a targeted correction to an existing interaction. Only fields the
    user explicitly references are changed; everything else is left intact.
    Every changed field is written to the audit log via crud_interaction.update.
    """
    interaction = crud_interaction.get(db, uuid.UUID(interaction_id))
    if not interaction:
        return {"success": False, "error": f"Interaction {interaction_id} not found."}

    current_state = {
        "hcp_name": interaction.hcp.name if interaction.hcp else None,
        "interaction_type": interaction.interaction_type.value,
        "meeting_date": interaction.meeting_date.isoformat(),
        "duration_minutes": interaction.duration_minutes,
        "products": interaction.products,
        "samples_shared": interaction.samples_shared,
        "brochures_shared": interaction.brochures_shared,
        "competitor_mentioned": interaction.competitor_mentioned,
        "sentiment": interaction.sentiment.value if interaction.sentiment else None,
        "followup_date": interaction.followup_date.isoformat()
        if interaction.followup_date
        else None,
        "summary": interaction.summary,
        "notes": interaction.notes,
    }

    system_prompt = prompts.EDIT_EXTRACTION_SYSTEM_PROMPT.format(
        current_state=current_state
    )
    diff = llm_client.invoke_json(system_prompt, user_message)

    if not diff:
        return {
            "success": False,
            "error": "Could not determine what to change from that message.",
        }

    change_reason = diff.pop("change_reason", "Correction via AI chat")

    # Handle HCP-name change specially: it targets the related HCP, not the interaction
    hcp_name_change = diff.pop("hcp_name", None)
    hcp_updated = False
    if hcp_name_change and interaction.hcp:
        interaction.hcp.name = hcp_name_change
        db.commit()
        hcp_updated = True

    # Drop HCP sub-fields that don't map onto Interaction
    for stray in ("hcp_specialty", "hcp_hospital", "hcp_city"):
        diff.pop(stray, None)

    # Coerce date strings
    for date_field in ("meeting_date", "followup_date"):
        if diff.get(date_field):
            try:
                diff[date_field] = dt.datetime.strptime(diff[date_field], "%Y-%m-%d").date()
            except ValueError:
                diff.pop(date_field, None)

    if diff.get("interaction_type") and diff["interaction_type"] not in ALLOWED_INTERACTION_TYPES:
        diff.pop("interaction_type")
    if diff.get("sentiment") and diff["sentiment"] not in ALLOWED_SENTIMENTS:
        diff.pop("sentiment")

    update_payload = InteractionUpdate(**diff)
    updated = crud_interaction.update(
        db,
        interaction,
        update_payload,
        changed_by="ai_agent",
        change_reason=change_reason,
    )

    return {
        "success": True,
        "hcp_updated": hcp_updated,
        "changed_fields": list(diff.keys()) + (["hcp_name"] if hcp_updated else []),
        "change_reason": change_reason,
        "interaction": {
            "id": str(updated.id),
            "hcp_name": updated.hcp.name if updated.hcp else None,
            "interaction_type": updated.interaction_type.value,
            "meeting_date": updated.meeting_date.isoformat(),
            "duration_minutes": updated.duration_minutes,
            "products": updated.products,
            "samples_shared": updated.samples_shared,
            "brochures_shared": updated.brochures_shared,
            "competitor_mentioned": updated.competitor_mentioned,
            "sentiment": updated.sentiment.value if updated.sentiment else None,
            "summary": updated.summary,
            "notes": updated.notes,
            "followup_date": updated.followup_date.isoformat()
            if updated.followup_date
            else None,
        },
    }


# ---------------------------------------------------------------------------
# Tool 3: LookupHCPHistory
# ---------------------------------------------------------------------------
def lookup_hcp_history(db: Session, hcp_name: str) -> dict[str, Any]:
    """
    Retrieves an HCP's interaction history: past visits, products discussed,
    visit frequency, and last follow-up — used both for direct chat queries
    ("what did we discuss with Dr. X last time?") and as context feeding
    GenerateSalesInsights.
    """
    hcp = crud_hcp.get_by_name(db, hcp_name) or crud_hcp.find_best_match(db, hcp_name)
    if not hcp:
        return {"success": False, "error": f"No HCP found matching '{hcp_name}'."}

    interactions = crud_interaction.list_by_hcp(db, hcp.id, limit=50)
    stats = crud_hcp.get_stats(db, hcp.id)

    all_products: set[str] = set()
    for i in interactions:
        if i.products:
            all_products.update(i.products)

    visit_dates = [i.meeting_date for i in interactions]
    visit_frequency_days = None
    if len(visit_dates) >= 2:
        sorted_dates = sorted(visit_dates, reverse=True)
        gaps = [
            (sorted_dates[idx] - sorted_dates[idx + 1]).days
            for idx in range(len(sorted_dates) - 1)
        ]
        visit_frequency_days = round(sum(gaps) / len(gaps), 1)

    history = [
        {
            "id": str(i.id),
            "date": i.meeting_date.isoformat(),
            "type": i.interaction_type.value,
            "products": i.products,
            "sentiment": i.sentiment.value if i.sentiment else None,
            "summary": i.summary,
            "followup_date": i.followup_date.isoformat() if i.followup_date else None,
        }
        for i in interactions
    ]

    return {
        "success": True,
        "hcp": {
            "id": str(hcp.id),
            "name": hcp.name,
            "specialty": hcp.specialty,
            "hospital": hcp.hospital,
            "city": hcp.city,
        },
        "total_visits": stats["total_interactions"],
        "last_visit_date": stats["last_interaction_date"].isoformat()
        if stats["last_interaction_date"]
        else None,
        "last_followup_date": stats["last_followup_date"].isoformat()
        if stats["last_followup_date"]
        else None,
        "average_days_between_visits": visit_frequency_days,
        "products_discussed_all_time": sorted(all_products),
        "history": history,
    }


# ---------------------------------------------------------------------------
# Tool 4: ScheduleFollowUp
# ---------------------------------------------------------------------------
def schedule_followup(
    db: Session,
    interaction_id: str,
    user_message: str | None = None,
    explicit_date: str | None = None,
) -> dict[str, Any]:
    """
    Creates (or updates) a follow-up reminder for an interaction. If no
    explicit date is given, suggests one 14 days out (configurable pattern
    based on sentiment: sooner for positive/actionable conversations).
    """
    interaction = crud_interaction.get(db, uuid.UUID(interaction_id))
    if not interaction:
        return {"success": False, "error": f"Interaction {interaction_id} not found."}

    followup_date: dt.date | None = None
    if explicit_date:
        try:
            followup_date = dt.datetime.strptime(explicit_date, "%Y-%m-%d").date()
        except ValueError:
            followup_date = None

    if not followup_date and user_message:
        # Ask the LLM to resolve a natural-language date expression
        result = llm_client.invoke_json(
            "Extract a single follow-up date from the user's message. "
            "Return ONLY JSON: {\"date\": \"YYYY-MM-DD\" or null}. "
            f"Current date is {dt.date.today().isoformat()}.",
            user_message,
        )
        if result.get("date"):
            try:
                followup_date = dt.datetime.strptime(result["date"], "%Y-%m-%d").date()
            except ValueError:
                followup_date = None

    suggested = False
    if not followup_date:
        # Sensible default: sooner if sentiment was positive (strike while hot),
        # further out if neutral/negative.
        days_out = 7 if interaction.sentiment and interaction.sentiment.value == "positive" else 14
        followup_date = interaction.meeting_date + dt.timedelta(days=days_out)
        suggested = True

    followup = crud_followup.create(
        db,
        FollowUpCreate(
            interaction_id=interaction.id,
            date=followup_date,
            notes=f"Follow-up for interaction with {interaction.hcp.name if interaction.hcp else 'HCP'}",
        ),
    )

    # Keep the interaction's followup_date in sync
    crud_interaction.update(
        db,
        interaction,
        InteractionUpdate(followup_date=followup_date),
        changed_by="ai_agent",
        change_reason="Follow-up scheduled",
    )

    return {
        "success": True,
        "followup_id": str(followup.id),
        "date": followup_date.isoformat(),
        "was_suggested": suggested,
        "hcp_name": interaction.hcp.name if interaction.hcp else None,
    }


# ---------------------------------------------------------------------------
# Tool 5: GenerateSalesInsights
# ---------------------------------------------------------------------------
def generate_sales_insights(db: Session, hcp_name: str) -> dict[str, Any]:
    """
    Produces relationship-level sales insights (interests, objections,
    recommended next discussion, suggested products, next best action) by
    feeding the HCP's interaction history to the LLM.
    """
    history_result = lookup_hcp_history(db, hcp_name)
    if not history_result.get("success"):
        return history_result

    context = {
        "hcp": history_result["hcp"],
        "total_visits": history_result["total_visits"],
        "average_days_between_visits": history_result["average_days_between_visits"],
        "products_discussed_all_time": history_result["products_discussed_all_time"],
        "history": history_result["history"],
    }

    insights = llm_client.invoke_json(
        prompts.INSIGHTS_SYSTEM_PROMPT, f"HCP context:\n{context}"
    )

    if not insights:
        return {
            "success": False,
            "error": "Could not generate insights from available history.",
        }

    return {
        "success": True,
        "hcp": history_result["hcp"],
        **insights,
    }


# ---------------------------------------------------------------------------
# LangChain @tool wrappers (for graph/tool-calling introspection & tracing)
# ---------------------------------------------------------------------------
# These thin wrappers exist so the tools are individually discoverable/
# traceable as LangChain Tool objects (e.g. for LangSmith tracing or a
# ToolNode-based graph variant), while the graph.py orchestration below
# calls the underlying functions directly with an explicit `db` session,
# since LangChain tool schemas can't carry a live SQLAlchemy Session.

@tool("LogInteraction")
def log_interaction_tool(user_message: str) -> str:
    """Extract structured HCP interaction data from free text and store it."""
    return "This tool requires a database session and is invoked via graph.py, not directly."


@tool("EditInteraction")
def edit_interaction_tool(user_message: str, interaction_id: str) -> str:
    """Apply a targeted correction to an existing logged interaction."""
    return "This tool requires a database session and is invoked via graph.py, not directly."


@tool("LookupHCPHistory")
def lookup_hcp_history_tool(hcp_name: str) -> str:
    """Retrieve an HCP's past visits, products discussed, and relationship history."""
    return "This tool requires a database session and is invoked via graph.py, not directly."


@tool("ScheduleFollowUp")
def schedule_followup_tool(interaction_id: str, user_message: str) -> str:
    """Create or suggest a follow-up reminder date for a logged interaction."""
    return "This tool requires a database session and is invoked via graph.py, not directly."


@tool("GenerateSalesInsights")
def generate_sales_insights_tool(hcp_name: str) -> str:
    """Generate relationship insights and next-best-action recommendations for an HCP."""
    return "This tool requires a database session and is invoked via graph.py, not directly."


ALL_TOOLS = [
    log_interaction_tool,
    edit_interaction_tool,
    lookup_hcp_history_tool,
    schedule_followup_tool,
    generate_sales_insights_tool,
]
