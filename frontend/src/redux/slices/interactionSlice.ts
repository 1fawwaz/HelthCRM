/**
 * interactionSlice — the heart of the Log Interaction screen.
 *
 * Holds:
 *  - the interaction list (with filters) for the history table,
 *  - the *current draft form values* shared between the manual form and the
 *    AI assistant (the AI's FormPatch is applied here, and React Hook Form
 *    resyncs from this state),
 *  - which fields were last populated by the AI (for highlight animation),
 *  - the currently open interaction id (so EditInteraction can target it).
 */
import { createAsyncThunk, createSlice, type PayloadAction } from '@reduxjs/toolkit';
import { interactionService, type InteractionFilters } from '../../services/interactionService';
import { extractErrorMessage } from '../../services/api';
import type {
  FormPatch,
  InteractionCreatePayload,
  InteractionFormValues,
  InteractionUpdatePayload,
  InteractionWithHCP,
} from '../../types';

export const emptyFormValues: InteractionFormValues = {
  hcp_name: '',
  hcp_specialty: '',
  hcp_hospital: '',
  hcp_city: '',
  interaction_type: 'in_person',
  meeting_date: new Date().toISOString().slice(0, 10),
  duration_minutes: '',
  products: '',
  samples_shared: '',
  brochures_shared: '',
  competitor_mentioned: '',
  sentiment: '',
  followup_date: '',
  summary: '',
  notes: '',
};

export interface InteractionState {
  items: InteractionWithHCP[];
  loading: boolean;
  saving: boolean;
  error: string | null;
  filters: InteractionFilters;
  /** Draft values shown in the form (source of truth shared with the AI). */
  formValues: InteractionFormValues;
  /** Field names last written by the AI — used for the highlight flash. */
  aiFilledFields: string[];
  /** AI extraction confidence for the current draft (0-1), if AI-populated. */
  aiConfidence: number | null;
  /** The interaction currently open in the form (null = new/unsaved). */
  currentInteractionId: string | null;
  currentHcpId: string | null;
}

const initialState: InteractionState = {
  items: [],
  loading: false,
  saving: false,
  error: null,
  filters: {},
  formValues: emptyFormValues,
  aiFilledFields: [],
  aiConfidence: null,
  currentInteractionId: null,
  currentHcpId: null,
};

export const fetchInteractions = createAsyncThunk<
  InteractionWithHCP[],
  InteractionFilters | undefined,
  { rejectValue: string }
>('interaction/fetchAll', async (filters, { rejectWithValue }) => {
  try {
    return await interactionService.list(filters);
  } catch (err) {
    return rejectWithValue(extractErrorMessage(err));
  }
});

export const createInteraction = createAsyncThunk<
  InteractionWithHCP,
  InteractionCreatePayload,
  { rejectValue: string }
>('interaction/create', async (payload, { rejectWithValue }) => {
  try {
    return await interactionService.create(payload);
  } catch (err) {
    return rejectWithValue(extractErrorMessage(err));
  }
});

export const updateInteraction = createAsyncThunk<
  InteractionWithHCP,
  { id: string; payload: InteractionUpdatePayload },
  { rejectValue: string }
>('interaction/update', async ({ id, payload }, { rejectWithValue }) => {
  try {
    return await interactionService.update(id, payload);
  } catch (err) {
    return rejectWithValue(extractErrorMessage(err));
  }
});

/** Converts a backend FormPatch (AI output) into flat form values. */
function patchToFormValues(patch: FormPatch): Partial<InteractionFormValues> {
  const out: Partial<InteractionFormValues> = {};
  if (patch.hcp_name != null) out.hcp_name = patch.hcp_name;
  if (patch.hcp_specialty != null) out.hcp_specialty = patch.hcp_specialty;
  if (patch.hcp_hospital != null) out.hcp_hospital = patch.hcp_hospital;
  if (patch.hcp_city != null) out.hcp_city = patch.hcp_city;
  if (patch.interaction_type != null)
    out.interaction_type = patch.interaction_type as InteractionFormValues['interaction_type'];
  if (patch.meeting_date != null) out.meeting_date = patch.meeting_date;
  if (patch.duration_minutes != null) out.duration_minutes = String(patch.duration_minutes);
  if (patch.products != null) out.products = patch.products.join(', ');
  if (patch.samples_shared != null) out.samples_shared = patch.samples_shared.join(', ');
  if (patch.brochures_shared != null) out.brochures_shared = patch.brochures_shared.join(', ');
  if (patch.competitor_mentioned != null) out.competitor_mentioned = patch.competitor_mentioned;
  if (patch.sentiment != null) out.sentiment = patch.sentiment as InteractionFormValues['sentiment'];
  if (patch.followup_date != null) out.followup_date = patch.followup_date;
  if (patch.summary != null) out.summary = patch.summary;
  if (patch.notes != null) out.notes = patch.notes;
  return out;
}

const interactionSlice = createSlice({
  name: 'interaction',
  initialState,
  reducers: {
    setFilters(state, action: PayloadAction<InteractionFilters>) {
      state.filters = action.payload;
    },
    /** Manual keystrokes flow back into the shared draft. */
    setFormValues(state, action: PayloadAction<InteractionFormValues>) {
      state.formValues = action.payload;
    },
    /** Applies an AI FormPatch on top of the current draft. */
    applyFormPatch(
      state,
      action: PayloadAction<{ patch: FormPatch; interactionId?: string | null; confidence?: number | null }>,
    ) {
      const { patch, interactionId, confidence } = action.payload;
      const values = patchToFormValues(patch);
      state.formValues = { ...state.formValues, ...values };
      state.aiFilledFields = Object.keys(values);
      if (confidence != null) state.aiConfidence = confidence;
      if (interactionId) state.currentInteractionId = interactionId;
    },
    clearAiHighlights(state) {
      state.aiFilledFields = [];
    },
    resetForm(state) {
      state.formValues = { ...emptyFormValues, meeting_date: new Date().toISOString().slice(0, 10) };
      state.aiFilledFields = [];
      state.aiConfidence = null;
      state.currentInteractionId = null;
      state.currentHcpId = null;
    },
    /** Loads an existing interaction into the form for editing. */
    loadInteractionIntoForm(state, action: PayloadAction<InteractionWithHCP>) {
      const i = action.payload;
      state.formValues = {
        hcp_name: i.hcp.name,
        hcp_specialty: i.hcp.specialty ?? '',
        hcp_hospital: i.hcp.hospital ?? '',
        hcp_city: i.hcp.city ?? '',
        interaction_type: i.interaction_type,
        meeting_date: i.meeting_date,
        duration_minutes: i.duration_minutes != null ? String(i.duration_minutes) : '',
        products: (i.products ?? []).join(', '),
        samples_shared: (i.samples_shared ?? []).join(', '),
        brochures_shared: (i.brochures_shared ?? []).join(', '),
        competitor_mentioned: i.competitor_mentioned ?? '',
        sentiment: i.sentiment ?? '',
        followup_date: i.followup_date ?? '',
        summary: i.summary ?? '',
        notes: i.notes ?? '',
      };
      state.currentInteractionId = i.id;
      state.currentHcpId = i.hcp_id;
      state.aiFilledFields = [];
      state.aiConfidence = i.ai_confidence;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchInteractions.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchInteractions.fulfilled, (state, action) => {
        state.loading = false;
        state.items = action.payload;
      })
      .addCase(fetchInteractions.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload ?? 'Failed to load interactions';
      })
      .addCase(createInteraction.pending, (state) => {
        state.saving = true;
      })
      .addCase(createInteraction.fulfilled, (state, action) => {
        state.saving = false;
        state.items.unshift(action.payload);
        state.currentInteractionId = action.payload.id;
        state.currentHcpId = action.payload.hcp_id;
      })
      .addCase(createInteraction.rejected, (state) => {
        state.saving = false;
      })
      .addCase(updateInteraction.pending, (state) => {
        state.saving = true;
      })
      .addCase(updateInteraction.fulfilled, (state, action) => {
        state.saving = false;
        const idx = state.items.findIndex((i) => i.id === action.payload.id);
        if (idx !== -1) state.items[idx] = action.payload;
      })
      .addCase(updateInteraction.rejected, (state) => {
        state.saving = false;
      });
  },
});

export const {
  setFilters,
  setFormValues,
  applyFormPatch,
  clearAiHighlights,
  resetForm,
  loadInteractionIntoForm,
} = interactionSlice.actions;
export default interactionSlice.reducer;
