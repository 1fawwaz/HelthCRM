"""
LangGraph orchestration graph for the HCP Interaction AI Assistant.

Flow (per assignment spec):

    START
      -> Intent Detection
      -> Tool Selection
      -> Tool Execution
      -> LLM Validation
      -> Database (persistence happens inside the tools themselves, since
         each tool is transactional; this node reconciles the final state)
      -> Response Generator
      -> END

No AI logic lives in FastAPI routes — app/api/chat.py only invokes
`run_agent(...)` from this module.
"""
import logging
import datetime as dt

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.langgraph import prompts, tools as tool_fns
from app.langgraph.state import AgentState
from app.services.llm_client import llm_client

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Node: Intent Detection
# ---------------------------------------------------------------------------
def intent_detection_node(state: AgentState) -> dict:
    conversation_context = "\n".join(
        f"{m['role']}: {m['content']}" for m in state.get("conversation_history", [])[-6:]
    ) or "(no prior context)"

    current_interaction = state.get("current_interaction") or {}
    current_interaction_summary = (
        str(current_interaction) if current_interaction else "(none currently open)"
    )

    prompt = prompts.INTENT_DETECTION_PROMPT.format(
        conversation_context=conversation_context,
        current_interaction_summary=current_interaction_summary,
        user_message=state["user_message"],
    )
    result = llm_client.invoke_json(
        "You are a precise JSON-only intent classifier.", prompt
    )
    intent = result.get("intent", "general_chat")
    valid_intents = {
        "log_interaction",
        "edit_interaction",
        "lookup_history",
        "schedule_followup",
        "generate_insights",
        "general_chat",
    }
    if intent not in valid_intents:
        intent = "general_chat"

    # Heuristic override: if the user is clearly correcting something and we
    # have no open interaction yet, treat it as a fresh log instead.
    if intent == "edit_interaction" and not state.get("current_interaction_id"):
        intent = "log_interaction"

    logger.info("Intent detected: %s (%s)", intent, result.get("reasoning", ""))
    return {"intent": intent}


# ---------------------------------------------------------------------------
# Node: Tool Selection
# ---------------------------------------------------------------------------
INTENT_TO_TOOL = {
    "log_interaction": "LogInteraction",
    "edit_interaction": "EditInteraction",
    "lookup_history": "LookupHCPHistory",
    "schedule_followup": "ScheduleFollowUp",
    "generate_insights": "GenerateSalesInsights",
    "general_chat": None,
}


def tool_selection_node(state: AgentState) -> dict:
    selected_tool = INTENT_TO_TOOL.get(state.get("intent", "general_chat"))
    logger.info("Tool selected: %s", selected_tool)
    return {"selected_tool": selected_tool}


# ---------------------------------------------------------------------------
# Node: Tool Execution
# ---------------------------------------------------------------------------
def _extract_hcp_name_hint(state: AgentState) -> str | None:
    """Best-effort HCP name for lookup/insights intents: prefer the currently
    open HCP, else ask the LLM to pull a name out of the raw message."""
    current_hcp = state.get("current_hcp") or {}
    if current_hcp.get("name"):
        return current_hcp["name"]

    result = llm_client.invoke_json(
        "Extract the healthcare professional's name mentioned in this message. "
        "Return ONLY JSON: {\"name\": string or null}.",
        state["user_message"],
    )
    return result.get("name")


def make_tool_execution_node(db_factory):
    """
    Returns a node function bound to a DB session factory. We inject the
    session this way (rather than storing it in AgentState) because
    SQLAlchemy Sessions aren't safely serializable/shareable across the
    graph's internal state-passing.
    """

    def tool_execution_node(state: AgentState) -> dict:
        selected_tool = state.get("selected_tool")
        db: Session = db_factory()
        try:
            if selected_tool == "LogInteraction":
                output = tool_fns.log_interaction(db, state["user_message"], current_date=dt.date.today())

            elif selected_tool == "EditInteraction":
                interaction_id = state.get("current_interaction_id")
                if not interaction_id:
                    output = {"success": False, "error": "No interaction is currently open to edit."}
                else:
                    output = tool_fns.edit_interaction(db, state["user_message"], interaction_id)

            elif selected_tool == "LookupHCPHistory":
                hcp_name = _extract_hcp_name_hint(state)
                if not hcp_name:
                    output = {"success": False, "error": "Could not identify which HCP to look up."}
                else:
                    output = tool_fns.lookup_hcp_history(db, hcp_name)

            elif selected_tool == "ScheduleFollowUp":
                interaction_id = state.get("current_interaction_id")
                if not interaction_id:
                    output = {"success": False, "error": "No interaction is currently open to schedule a follow-up for."}
                else:
                    output = tool_fns.schedule_followup(
                        db, interaction_id, user_message=state["user_message"]
                    )

            elif selected_tool == "GenerateSalesInsights":
                hcp_name = _extract_hcp_name_hint(state)
                if not hcp_name:
                    output = {"success": False, "error": "Could not identify which HCP to analyze."}
                else:
                    output = tool_fns.generate_sales_insights(db, hcp_name)

            else:
                output = {"success": True, "message": "general_chat - no tool needed"}

        finally:
            db.close()

        tool_output_record = {"tool": selected_tool, "output": output}

        # Fold tool output into form_state / current_hcp / current_interaction
        patch: dict = {"tool_outputs": [tool_output_record]}

        if selected_tool in ("LogInteraction", "EditInteraction") and output.get("success"):
            interaction_data = output.get("interaction", {})
            hcp_data = output.get("hcp", {})
            patch["form_state"] = {**hcp_data_prefixed(hcp_data), **interaction_data}
            if hcp_data:
                patch["current_hcp"] = hcp_data
                patch["current_hcp_id"] = hcp_data.get("id")
            if interaction_data.get("id"):
                patch["current_interaction"] = interaction_data
                patch["current_interaction_id"] = interaction_data["id"]
            if "confidence" in output:
                patch["ai_confidence"] = output["confidence"]

        return patch

    return tool_execution_node


def hcp_data_prefixed(hcp_data: dict) -> dict:
    """Maps hcp sub-object fields onto the flat form_state keys the frontend expects."""
    if not hcp_data:
        return {}
    return {
        "hcp_name": hcp_data.get("name"),
        "hcp_specialty": hcp_data.get("specialty"),
        "hcp_hospital": hcp_data.get("hospital"),
        "hcp_city": hcp_data.get("city"),
    }


# ---------------------------------------------------------------------------
# Node: LLM Validation
# ---------------------------------------------------------------------------
def validation_node(state: AgentState) -> dict:
    tool_outputs = state.get("tool_outputs", [])
    if not tool_outputs:
        return {"is_valid": True, "validation_errors": []}

    last_output = tool_outputs[-1]["output"]
    if not last_output.get("success", False):
        # Tool already reported a business-logic error; surface it directly.
        return {
            "is_valid": False,
            "validation_errors": [last_output.get("error", "Unknown error")],
        }

    interaction_data = last_output.get("interaction")
    if not interaction_data:
        return {"is_valid": True, "validation_errors": []}

    result = llm_client.invoke_json(
        prompts.VALIDATION_SYSTEM_PROMPT, f"Proposed record:\n{interaction_data}"
    )
    is_valid = result.get("is_valid", True)
    errors = result.get("errors", [])
    return {"is_valid": is_valid, "validation_errors": errors}


# ---------------------------------------------------------------------------
# Node: Database (reconciliation / no-op since tools persist directly)
# ---------------------------------------------------------------------------
def database_node(state: AgentState) -> dict:
    """
    Tools are transactional and already commit within their own DB session.
    This node exists as an explicit graph stage (per the required workflow
    diagram) and is where we would roll back / soft-delete on failed
    validation in a stricter two-phase-commit design. Here we log intent only.
    """
    if not state.get("is_valid", True):
        logger.warning(
            "Validation flagged issues for session %s: %s",
            state.get("session_id"),
            state.get("validation_errors"),
        )
    return {}


# ---------------------------------------------------------------------------
# Node: Response Generator
# ---------------------------------------------------------------------------
def response_generator_node(state: AgentState) -> dict:
    tool_outputs = state.get("tool_outputs", [])
    selected_tool = state.get("selected_tool")

    if not tool_outputs or selected_tool is None:
        # general_chat path
        reply = llm_client.invoke_json(
            "You are a helpful, concise AI assistant for a pharmaceutical CRM. "
            "Respond conversationally in plain text wrapped as JSON: "
            '{"reply": "<your response>"}',
            state["user_message"],
        ).get("reply")
        return {"assistant_reply": reply or "I'm here to help you log HCP interactions — what would you like to record?"}

    last_output = tool_outputs[-1]["output"]

    if state.get("validation_errors"):
        errors_text = "; ".join(state["validation_errors"])
        prompt = (
            f"The {selected_tool} tool produced this result but validation found issues: "
            f"{errors_text}.\nTool result: {last_output}\n"
            "Write a short, friendly message telling the rep what's missing or wrong "
            "and asking them to clarify."
        )
    else:
        prompt = prompts.RESPONSE_GENERATION_PROMPT.format(
            tool_name=selected_tool, tool_result=last_output
        )

    reply = llm_client.invoke([_as_human_message(prompt)])
    return {"assistant_reply": reply.strip() if isinstance(reply, str) else str(reply)}


def _as_human_message(text: str):
    from langchain_core.messages import HumanMessage

    return HumanMessage(content=text)


# ---------------------------------------------------------------------------
# Graph assembly
# ---------------------------------------------------------------------------
def build_graph(db_factory):
    """
    Builds and compiles the LangGraph StateGraph.

    `db_factory` is a zero-arg callable returning a new SQLAlchemy Session
    (typically `SessionLocal`), invoked once per tool-execution node call.
    """
    graph = StateGraph(AgentState)

    graph.add_node("intent_detection", intent_detection_node)
    graph.add_node("tool_selection", tool_selection_node)
    graph.add_node("tool_execution", make_tool_execution_node(db_factory))
    graph.add_node("llm_validation", validation_node)
    graph.add_node("database", database_node)
    graph.add_node("response_generator", response_generator_node)

    graph.set_entry_point("intent_detection")
    graph.add_edge("intent_detection", "tool_selection")
    graph.add_edge("tool_selection", "tool_execution")
    graph.add_edge("tool_execution", "llm_validation")
    graph.add_edge("llm_validation", "database")
    graph.add_edge("database", "response_generator")
    graph.add_edge("response_generator", END)

    return graph.compile()
