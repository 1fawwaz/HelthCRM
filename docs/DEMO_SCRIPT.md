# Demo Script — 10–15 Minute Interview Presentation

Run beforehand: PostgreSQL up, `alembic upgrade head`, `python -m app.seed`, backend on :8000, frontend on :5173, valid `GROQ_API_KEY` in `backend/.env`. Keep a second browser tab open on http://localhost:8000/docs.

---

## 0:00–1:30 — Framing (talk over the Log Interaction screen)

> "Field reps hate CRM data entry — they do it in the car after a visit, so records end up sparse and late. This module inverts that: the rep just *tells* the system what happened, and an AI agent structures it. The left side is a classic validated form; the right side is a LangGraph agent on Groq. They share one Redux draft, so everything the AI does is visible, editable, and auditable."

Point out the stack in one breath: React 19 + Redux Toolkit + Tailwind, FastAPI + SQLAlchemy + PostgreSQL, LangGraph orchestration with `gemma2-9b-it` primary and `llama-3.3-70b-versatile` fallback.

## 1:30–4:30 — Tool 1: LogInteraction (the money demo)

Paste into the chat:

> *Met Dr. Emily Carter, a neurologist at St. Mary's in Boston, this morning for about 25 minutes. Discussed NeuroCalm, left 3 samples and a dosing brochure. Very positive, but she's also talking to the BrainEase rep. Follow up in two weeks.*

While it runs, narrate the graph: **intent detection → tool selection → tool execution → LLM validation → database → response generator**.

When the form flashes blue, call out:
- the **✦ AI** markers and highlight animation on populated fields,
- the **confidence badge**,
- follow-up date computed as *today + 14*,
- the tool-trace chip (`🛠 LogInteraction`) under the reply,
- the summary field: "AI wrote this, and I can edit it before saving" — tweak a word, hit **Save**.

## 4:30–6:30 — Tool 2: EditInteraction + audit trail

Type: *"Actually, change the samples from 3 to 5, and it was 40 minutes, not 25."*

Show only those two fields update. Then the differentiator — switch to the **/docs** tab and call `GET /interaction/{id}/audit-log`:

> "Every change — human or AI — is recorded with old value, new value, actor (`ai_agent` here), and reason. In pharma, an AI touching CRM records without an audit trail is a compliance non-starter, so this is field-level and automatic."

## 6:30–8:00 — Tool 3: LookupHCPHistory

Type: *"What did we discuss with Dr. Anjali Sharma in previous visits?"*

Narrate: fuzzy name match, aggregate of visits, products, sentiment trend, average days between visits — "this tool is pure retrieval; the LLM only phrases the answer, so it can't invent history."

## 8:00–9:30 — Tools 4 & 5: ScheduleFollowUp + GenerateSalesInsights

- *"Schedule a follow-up with Dr. Carter for next Friday."* → open the **Follow-ups** page, show the row (and the overdue badge logic).
- *"Give me sales insights for Dr. Sharma."* → point out the recommendation references her real history (Cardiozen interest, Vascunorm price objection) because the tool feeds actual DB records into the prompt.

## 9:30–11:00 — The manual path & resilience

- Open **Interactions**, filter by sentiment, search "Cardiozen", click **Open** on a record → it loads into the form for manual editing.
- Say: "If Groq is down entirely, `/chat` returns a structured 503 with `error_type: llm_unavailable` — the UI toasts it and the manual form keeps working. Primary→fallback model retry happens before that. AI-first, never AI-only."

## 11:00–13:00 — Architecture close (README diagrams on screen)

30 seconds each:
1. **Graph topology** — validation sits *between* tool execution and the DB write by construction, not convention.
2. **Shared form draft in Redux** — the AI emits a `FormPatch`; one reducer applies it; React Hook Form rehydrates. No duplicated state.
3. **Strict-JSON extraction prompts** — nulls for missing data, confidence score surfaced, Pydantic revalidates server-side.
4. **`scripts/verify_groq.py`** — run it live if time allows: full per-tool trace of prompt → raw LLM response → parsed JSON → DB diff.

## 13:00–15:00 — Q&A buffer

Likely questions, prepared answers:
- **Why LangGraph over plain function-calling?** Deterministic, inspectable control flow; the validation gate is a graph edge, and new nodes (compliance checks, human-in-the-loop approval) slot in without rewiring prompts.
- **Hallucination control?** Strict-JSON prompts with explicit "null if unstated", LLM validation node, Pydantic revalidation, confidence surfaced to the user, audit trail for accountability.
- **Scaling?** Stateless API workers behind a load balancer; session state lives in Postgres; Groq calls are the latency floor, so add streaming and caching of HCP-history prompts next.
- **What would you build next?** Voice input, offline drafts, embeddings-based HCP matching, and a human-approval step in the graph for edits above a risk threshold.
