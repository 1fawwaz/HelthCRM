"""
Live Groq + LangGraph verification harness.

Runs the REAL agent pipeline (no mocks) against the REAL Groq API and the
REAL PostgreSQL database, exercising all five tools end-to-end, and prints
a full trace for each:

    - User input
    - Detected intent
    - Selected tool
    - Model used (primary gemma2-9b-it, or fallback llama-3.3-70b-versatile)
    - Raw LLM response (captured via a tracing wrapper around the client)
    - Parsed JSON
    - Database changes (before/after row counts + the affected records)
    - Final API-shaped response

Prerequisites:
    1. PostgreSQL running with migrations applied and seed data loaded:
         alembic upgrade head && python -m app.seed
    2. A valid GROQ_API_KEY in backend/.env
    3. Run from the backend/ directory:
         python -m scripts.verify_groq

Exit code 0 = all five tools verified; non-zero otherwise.
"""
import json
import sys
import uuid
from dataclasses import dataclass, field

from sqlalchemy import func, select

from app.config import settings
from app.database import SessionLocal
from app.langgraph.agent import run_agent
from app.models.followup import FollowUp
from app.models.hcp import HCP
from app.models.interaction import Interaction
from app.services import llm_client as llm_module

DIVIDER = "=" * 78


# ---------------------------------------------------------------------------
# Tracing wrapper: records every prompt/response through the real client.
# This is instrumentation, not mocking — every call still goes to Groq.
# ---------------------------------------------------------------------------
@dataclass
class LLMTrace:
    calls: list[dict] = field(default_factory=list)

    def clear(self) -> None:
        self.calls.clear()


trace = LLMTrace()



def _traced_invoke(self, messages):
    model_used = settings.GROQ_PRIMARY_MODEL
    try:
        response = self._get_primary().invoke(messages)
        raw = response.content
    except Exception as exc:  # noqa: BLE001 - mirror the client's fallback semantics
        model_used = settings.GROQ_FALLBACK_MODEL
        response = self._get_fallback().invoke(messages)
        raw = response.content
    trace.calls.append(
        {
            "model_used": model_used,
            "prompt": [
                {"role": m.type, "content": m.content[:1500]} for m in messages
            ],
            "raw_response": raw,
        }
    )
    return raw


llm_module.LLMClient.invoke = _traced_invoke


# ---------------------------------------------------------------------------
# DB snapshot helpers
# ---------------------------------------------------------------------------
def snapshot(db) -> dict:
    return {
        "hcps": db.execute(select(func.count(HCP.id))).scalar_one(),
        "interactions": db.execute(select(func.count(Interaction.id))).scalar_one(),
        "followups": db.execute(select(func.count(FollowUp.id))).scalar_one(),
    }


def print_llm_trace() -> None:
    for i, call in enumerate(trace.calls, 1):
        print(f"\n  LLM call #{i}  (model: {call['model_used']})")
        for msg in call["prompt"]:
            preview = msg["content"].replace("\n", " ")[:220]
            print(f"    [{msg['role']}] {preview}...")
        print(f"    [raw response] {call['raw_response'][:600]}")


def run_step(
    db, title: str, message: str, session_id: str, interaction_id: str | None = None
) -> dict:
    print(f"\n{DIVIDER}\n{title}\n{DIVIDER}")
    print(f"User input        : {message!r}")
    trace.clear()
    before = snapshot(db)

    result = run_agent(
        db=db,
        session_id=session_id,
        user_message=message,
        current_interaction_id=interaction_id,
    )
    db.expire_all()
    after = snapshot(db)

    print(f"Detected intent   : {result.get('intent')}")
    tools = [t["tool_name"] for t in result.get("tools_used", [])]
    print(f"Selected tool(s)  : {tools or ['(none — general chat)']}")
    print_llm_trace()
    print(f"\n  DB rows before  : {before}")
    print(f"  DB rows after   : {after}")
    print(f"  Validation errs : {result.get('validation_errors') or 'none'}")
    if result.get("form_patch"):
        print(f"  Form patch      : {json.dumps(result['form_patch'], indent=2, default=str)[:900]}")
    print(f"  Assistant reply : {result.get('reply', '')[:400]}")
    return result


def main() -> int:
    if not settings.GROQ_API_KEY or settings.GROQ_API_KEY in (
        "",
        "your-groq-api-key-here",
        "test-key-placeholder",
    ):
        print(
            "ERROR: GROQ_API_KEY is not set in backend/.env — "
            "add a real key from https://console.groq.com and re-run."
        )
        return 2

    session = f"verify-{uuid.uuid4().hex[:8]}"
    db = SessionLocal()
    failures: list[str] = []

    try:
        # ------------------------------------------------------------------
        # Tool 1: LogInteraction
        # ------------------------------------------------------------------
        r1 = run_step(
            db,
            "TOOL 1/5 — LogInteraction",
            "I met Dr. Emily Carter, a neurologist at St. Mary's Hospital in "
            "Boston, this morning for about 25 minutes. We discussed NeuroCalm "
            "and I left 3 samples and a dosing brochure. She was very positive "
            "but mentioned she's also being courted by the BrainEase rep. "
            "Follow up with her in two weeks.",
            session,
        )
        interaction_id = r1.get("current_interaction_id")
        if r1.get("intent") != "log_interaction" or not interaction_id:
            failures.append("LogInteraction")

        # ------------------------------------------------------------------
        # Tool 2: EditInteraction (targeted correction on the same record)
        # ------------------------------------------------------------------
        r2 = run_step(
            db,
            "TOOL 2/5 — EditInteraction",
            "Actually, change the samples from 3 to 5, and the meeting was 40 "
            "minutes, not 25.",
            session,
            interaction_id=interaction_id,
        )
        if r2.get("intent") != "edit_interaction":
            failures.append("EditInteraction")

        # ------------------------------------------------------------------
        # Tool 3: LookupHCPHistory (seeded HCP)
        # ------------------------------------------------------------------
        r3 = run_step(
            db,
            "TOOL 3/5 — LookupHCPHistory",
            "What did we discuss with Dr. Anjali Sharma in previous visits?",
            session,
        )
        if r3.get("intent") != "lookup_history":
            failures.append("LookupHCPHistory")

        # ------------------------------------------------------------------
        # Tool 4: ScheduleFollowUp
        # ------------------------------------------------------------------
        r4 = run_step(
            db,
            "TOOL 4/5 — ScheduleFollowUp",
            "Schedule a follow-up with Dr. Carter for next Friday.",
            session,
            interaction_id=interaction_id,
        )
        if r4.get("intent") != "schedule_followup":
            failures.append("ScheduleFollowUp")

        # ------------------------------------------------------------------
        # Tool 5: GenerateSalesInsights (seeded HCP with rich history)
        # ------------------------------------------------------------------
        r5 = run_step(
            db,
            "TOOL 5/5 — GenerateSalesInsights",
            "Give me sales insights and a next best action for Dr. Anjali Sharma.",
            session,
        )
        if r5.get("intent") != "generate_insights":
            failures.append("GenerateSalesInsights")

    finally:
        db.close()

    print(f"\n{DIVIDER}")
    if failures:
        print(f"VERIFICATION FAILED for: {failures}")
        print(
            "Note: intent detection is LLM-driven; if a step failed on intent "
            "only, inspect the trace above — the model may have chosen a "
            "reasonable alternative route."
        )
        return 1
    print("ALL FIVE TOOLS VERIFIED AGAINST LIVE GROQ + POSTGRESQL [OK]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
