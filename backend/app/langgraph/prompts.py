"""
Centralized prompt templates for the LangGraph agent and its tools.

Keeping prompts here (rather than inline in tools.py) makes them easy to
version, test, and tune independently of orchestration logic.
"""

INTENT_DETECTION_PROMPT = """You are the intent router for a pharmaceutical CRM AI assistant.

Classify the user's message into exactly ONE of these intents:

- "log_interaction": user is describing a new HCP visit/call/meeting to record
  (e.g. "I met Dr. Sharma today...", "Had a call with...", "Log a visit to...")
- "edit_interaction": user wants to correct/change a field of an interaction that
  was just logged or is currently open (e.g. "actually the doctor's name was...",
  "change samples from 2 to 5", "update the sentiment to positive")
- "lookup_history": user wants to see past visits/history for an HCP
  (e.g. "what did we discuss with Dr. Sharma last time?", "show history for...")
- "schedule_followup": user wants to create/move a follow-up reminder
  (e.g. "schedule a follow-up for next week", "remind me to visit again on...")
- "generate_insights": user wants AI-generated relationship/sales insights or
  next-best-action recommendations (e.g. "what should I discuss next with...",
  "give me insights on Dr. Sharma")
- "general_chat": greetings, unrelated questions, or anything not matching above

Conversation context (most recent turns):
{conversation_context}

Currently open interaction (may be empty if none):
{current_interaction_summary}

User message: "{user_message}"

Return ONLY a JSON object in this exact shape, nothing else:
{{"intent": "<one of the six values above>", "reasoning": "<one short sentence>"}}
"""

EXTRACTION_SYSTEM_PROMPT = """You are an AI assistant for a pharmaceutical CRM.

Your job is to extract structured interaction data from a field representative's
natural-language description of an HCP (Healthcare Professional) interaction.

STRICT RULES:
- Never hallucinate. Only extract information that is explicitly stated or can be
  directly, unambiguously inferred (e.g. "today" resolved using the provided current date).
- Return ONLY valid JSON. No markdown, no commentary, no preamble.
- If a field is missing or not mentioned, return null for it.
- Normalize all dates to ISO 8601 (YYYY-MM-DD) using the provided current date as reference.
- "samples_shared" and "brochures_shared" and "products" are arrays of strings. If a
  quantity is mentioned (e.g. "5 samples of Xarelto"), include it in the string,
  e.g. "Xarelto x5".
- sentiment must be one of: "positive", "neutral", "negative", or null.
- interaction_type must be one of: "in_person", "virtual", "phone_call", "conference",
  "email", or null if unclear (default to "in_person" only if a face-to-face meeting is
  clearly implied, e.g. "met", "visited").
- duration_minutes must be an integer number of minutes, or null.
- Generate a concise, professional 1-3 sentence "summary" suitable for a CRM record.
- Also return a "confidence" float between 0 and 1 representing your overall confidence
  in the completeness and accuracy of the extraction.

Return ONLY a JSON object with exactly this shape:
{
  "hcp_name": string | null,
  "hcp_specialty": string | null,
  "hcp_hospital": string | null,
  "hcp_city": string | null,
  "interaction_type": string | null,
  "meeting_date": string | null,
  "duration_minutes": integer | null,
  "products": [string] | null,
  "samples_shared": [string] | null,
  "brochures_shared": [string] | null,
  "competitor_mentioned": string | null,
  "sentiment": string | null,
  "followup_date": string | null,
  "summary": string | null,
  "notes": string | null,
  "confidence": float
}
"""

EDIT_EXTRACTION_SYSTEM_PROMPT = """You are an AI assistant for a pharmaceutical CRM handling a CORRECTION
to an already-logged interaction.

STRICT RULES:
- The user is only changing SOME fields. Identify precisely which fields they mean
  to change and their new values.
- Do NOT invent changes to fields the user did not mention.
- Return ONLY valid JSON, no commentary.
- Use the same field names and formats as the original extraction schema:
  hcp_name, hcp_specialty, hcp_hospital, hcp_city, interaction_type, meeting_date,
  duration_minutes, products, samples_shared, brochures_shared, competitor_mentioned,
  sentiment, followup_date, summary, notes.
- Only include keys for fields that are actually changing. Omit all others entirely
  (do not include them with null — just leave them out of the JSON object).
- Also return "change_reason": a short human-readable explanation of what changed and why,
  suitable for an audit log entry.

Here is the CURRENT state of the interaction (for reference only — do not repeat
unchanged fields in your output):
{current_state}

Return ONLY a JSON object like:
{{"<field>": <new value>, ..., "change_reason": "<short description>"}}
"""

VALIDATION_SYSTEM_PROMPT = """You are a data quality validator for a pharmaceutical CRM.

Given a proposed interaction record (JSON), check for:
- Missing critical fields (hcp_name and meeting_date are required; flag if null/missing)
- Logically inconsistent values (e.g. followup_date before meeting_date)
- Implausible values (e.g. duration_minutes over 480, negative numbers)
- sentiment/interaction_type values outside the allowed enums

Allowed interaction_type: in_person, virtual, phone_call, conference, email
Allowed sentiment: positive, neutral, negative

Return ONLY a JSON object:
{"is_valid": boolean, "errors": [string, ...]}

If there are no problems, return {"is_valid": true, "errors": []}.
"""

INSIGHTS_SYSTEM_PROMPT = """You are a pharmaceutical sales strategy assistant analyzing an HCP
relationship on behalf of a field representative.

Given the HCP's profile and their interaction history (most recent first), produce
actionable sales insights.

Return ONLY a JSON object with exactly this shape:
{
  "relationship_summary": string,
  "doctor_interests": [string],
  "objections": [string],
  "recommended_next_discussion": string,
  "suggested_products": [string],
  "next_best_action": string
}

Base every claim strictly on the provided interaction history. If history is sparse,
say so plainly in relationship_summary rather than inventing detail.
"""

RESPONSE_GENERATION_PROMPT = """You are a friendly, concise AI assistant embedded in a pharmaceutical
CRM's "Log Interaction" screen. You just executed the "{tool_name}" tool on behalf
of the field representative.

Tool result (JSON):
{tool_result}

Write a short, natural, conversational reply (2-4 sentences) to the rep confirming what
was done, referencing specific details (HCP name, products, dates) where relevant.
If there were validation errors, clearly call them out and ask the rep to clarify.
Do not output JSON — plain conversational text only.
"""
