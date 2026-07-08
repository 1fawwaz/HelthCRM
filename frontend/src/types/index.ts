/**
 * Shared domain types — mirror of the backend Pydantic schemas.
 */

export type InteractionType =
  | 'in_person'
  | 'virtual'
  | 'phone_call'
  | 'conference'
  | 'email';

export type Sentiment = 'positive' | 'neutral' | 'negative';

export type FollowUpStatus = 'pending' | 'completed' | 'cancelled';

export interface HCP {
  id: string;
  name: string;
  specialty: string | null;
  hospital: string | null;
  city: string | null;
  created_at: string;
  updated_at: string;
}

export interface HCPWithStats extends HCP {
  total_interactions: number;
  last_interaction_date: string | null;
  last_followup_date: string | null;
}

export interface Interaction {
  id: string;
  hcp_id: string;
  interaction_type: InteractionType;
  meeting_date: string;
  duration_minutes: number | null;
  products: string[] | null;
  samples_shared: string[] | null;
  brochures_shared: string[] | null;
  competitor_mentioned: string | null;
  sentiment: Sentiment | null;
  summary: string | null;
  notes: string | null;
  followup_date: string | null;
  ai_confidence: number | null;
  source: string;
  created_at: string;
  updated_at: string;
}

export interface InteractionWithHCP extends Interaction {
  hcp: HCP;
}

/** Payload for POST /interaction — supports inline HCP creation. */
export interface InteractionCreatePayload {
  hcp_id?: string | null;
  hcp_name?: string | null;
  hcp_specialty?: string | null;
  hcp_hospital?: string | null;
  hcp_city?: string | null;
  interaction_type: InteractionType;
  meeting_date: string;
  duration_minutes?: number | null;
  products?: string[] | null;
  samples_shared?: string[] | null;
  brochures_shared?: string[] | null;
  competitor_mentioned?: string | null;
  sentiment?: Sentiment | null;
  summary?: string | null;
  notes?: string | null;
  followup_date?: string | null;
  source?: string;
  ai_confidence?: number | null;
}

export type InteractionUpdatePayload = Partial<
  Omit<InteractionCreatePayload, 'hcp_name' | 'hcp_specialty' | 'hcp_hospital' | 'hcp_city' | 'source'>
>;

export interface FollowUp {
  id: string;
  interaction_id: string;
  date: string;
  status: FollowUpStatus;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface FollowUpWithContext extends FollowUp {
  hcp_name: string;
  hcp_id: string;
  interaction_summary: string | null;
}

export interface AuditLogEntry {
  id: string;
  field_name: string;
  old_value: string | null;
  new_value: string | null;
  changed_by: 'user' | 'ai_agent';
  change_reason: string | null;
  created_at: string;
}

// ---------- Chat / AI assistant ----------

export interface ToolCallTrace {
  tool_name: string;
  input_summary: string | null;
  output_summary: string | null;
}

/** Patch the AI applies to the form; every field optional. */
export interface FormPatch {
  id?: string | null;
  hcp_name?: string | null;
  hcp_specialty?: string | null;
  hcp_hospital?: string | null;
  hcp_city?: string | null;
  interaction_type?: string | null;
  meeting_date?: string | null;
  duration_minutes?: number | null;
  products?: string[] | null;
  samples_shared?: string[] | null;
  brochures_shared?: string[] | null;
  competitor_mentioned?: string | null;
  sentiment?: string | null;
  summary?: string | null;
  notes?: string | null;
  followup_date?: string | null;
}

export interface ChatRequest {
  session_id: string;
  message: string;
  current_interaction_id?: string | null;
  current_hcp_id?: string | null;
}

export interface ChatResponse {
  session_id: string;
  reply: string;
  intent: string | null;
  tools_used: ToolCallTrace[];
  form_patch: FormPatch | null;
  interaction: Interaction | null;
  confidence: number | null;
  validation_errors: string[];
  created_at: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  toolsUsed?: ToolCallTrace[];
  confidence?: number | null;
  isTyping?: boolean;
  createdAt: string;
}

// ---------- UI ----------

export interface Toast {
  id: string;
  type: 'success' | 'error' | 'info';
  message: string;
}

/** Flat form model used by React Hook Form on the Log Interaction screen. */
export interface InteractionFormValues {
  hcp_name: string;
  hcp_specialty: string;
  hcp_hospital: string;
  hcp_city: string;
  interaction_type: InteractionType;
  meeting_date: string;
  duration_minutes: string; // kept as string in the form; parsed on submit
  products: string; // comma-separated in the form
  samples_shared: string;
  brochures_shared: string;
  competitor_mentioned: string;
  sentiment: '' | Sentiment;
  followup_date: string;
  summary: string;
  notes: string;
}
