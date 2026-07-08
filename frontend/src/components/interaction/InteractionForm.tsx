/**
 * InteractionForm — left side of the split screen.
 *
 * Bidirectional sync with Redux:
 *  - When the AI applies a FormPatch (interactionSlice.applyFormPatch),
 *    formValues change in the store → useEffect reset()s RHF with the new
 *    values, and aiFilledFields drives the highlight animation.
 *  - On submit, values are parsed (comma lists → arrays, strings → numbers)
 *    and POSTed / PUT depending on whether an interaction is open.
 */
import { useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { useAppDispatch, useAppSelector } from '../../hooks/redux';
import {
  clearAiHighlights,
  createInteraction,
  resetForm,
  setFormValues,
  updateInteraction,
} from '../../redux/slices/interactionSlice';
import { useToast } from '../../hooks/useToast';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { SelectField, TextareaField, TextField } from '../ui/FormFields';
import type { InteractionFormValues, Sentiment } from '../../types';

const INTERACTION_TYPES = [
  { value: 'in_person', label: 'In-person' },
  { value: 'virtual', label: 'Virtual' },
  { value: 'phone_call', label: 'Phone call' },
  { value: 'conference', label: 'Conference' },
  { value: 'email', label: 'Email' },
];

const SENTIMENTS = [
  { value: '', label: '— Select —' },
  { value: 'positive', label: 'Positive' },
  { value: 'neutral', label: 'Neutral' },
  { value: 'negative', label: 'Negative' },
];

/** "a, b , c" → ["a","b","c"]; empty → null */
function parseList(value: string): string[] | null {
  const items = value
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
  return items.length ? items : null;
}

export function InteractionForm() {
  const dispatch = useAppDispatch();
  const toast = useToast();
  const { formValues, aiFilledFields, aiConfidence, currentInteractionId, saving } =
    useAppSelector((s) => s.interaction);

  const {
    register,
    handleSubmit,
    reset,
    getValues,
    formState: { errors },
  } = useForm<InteractionFormValues>({ defaultValues: formValues });

  // Redux → RHF: AI patches (or loading an existing record) re-hydrate the form.
  useEffect(() => {
    reset(formValues);
    if (aiFilledFields.length > 0) {
      const t = setTimeout(() => dispatch(clearAiHighlights()), 2000);
      return () => clearTimeout(t);
    }
  }, [formValues, reset, aiFilledFields.length, dispatch]);

  // RHF → Redux: keep the store's draft current so /chat sends fresh context.
  const syncToStore = () => {
    dispatch(setFormValues(getValues()));
  };

  const isAi = (field: string) => aiFilledFields.includes(field);

  const onSubmit = async (values: InteractionFormValues) => {
    const payload = {
      interaction_type: values.interaction_type,
      meeting_date: values.meeting_date,
      duration_minutes: values.duration_minutes ? Number(values.duration_minutes) : null,
      products: parseList(values.products),
      samples_shared: parseList(values.samples_shared),
      brochures_shared: parseList(values.brochures_shared),
      competitor_mentioned: values.competitor_mentioned.trim() || null,
      sentiment: (values.sentiment || null) as Sentiment | null,
      summary: values.summary.trim() || null,
      notes: values.notes.trim() || null,
      followup_date: values.followup_date || null,
    };

    const action = currentInteractionId
      ? await dispatch(updateInteraction({ id: currentInteractionId, payload }))
      : await dispatch(
          createInteraction({
            ...payload,
            hcp_name: values.hcp_name.trim(),
            hcp_specialty: values.hcp_specialty.trim() || null,
            hcp_hospital: values.hcp_hospital.trim() || null,
            hcp_city: values.hcp_city.trim() || null,
            source: 'manual',
          }),
        );

    if (action.meta.requestStatus === 'fulfilled') {
      toast('success', currentInteractionId ? 'Interaction updated.' : 'Interaction saved.');
      dispatch(setFormValues(values)); // keep draft in sync post-save
    } else {
      toast('error', (action.payload as string) ?? 'Save failed.');
    }
  };

  const onNew = () => {
    dispatch(resetForm());
    toast('info', 'Started a new interaction.');
  };

  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
        <div>
          <h2 className="text-base font-semibold text-slate-900">Log Interaction</h2>
          <p className="text-xs text-slate-500">
            {currentInteractionId
              ? 'Editing saved interaction — changes are audited'
              : 'Fill manually, or let the AI assistant populate it'}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {aiConfidence != null && (
            <Badge color={aiConfidence >= 0.8 ? 'green' : aiConfidence >= 0.5 ? 'yellow' : 'red'}>
              AI confidence {(aiConfidence * 100).toFixed(0)}%
            </Badge>
          )}
          {currentInteractionId && <Badge color="blue">Saved</Badge>}
        </div>
      </div>

      {/* Form body */}
      <form
        onSubmit={handleSubmit(onSubmit)}
        onBlur={syncToStore}
        className="flex-1 space-y-5 overflow-y-auto px-5 py-4"
      >
        {/* HCP section */}
        <fieldset className="space-y-3">
          <legend className="text-sm font-semibold text-slate-800">Healthcare Professional</legend>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <TextField
              label="HCP Name *"
              placeholder="Dr. Jane Smith"
              aiFilled={isAi('hcp_name')}
              error={errors.hcp_name?.message}
              disabled={!!currentInteractionId}
              {...register('hcp_name', { required: 'HCP name is required' })}
            />
            <TextField
              label="Specialty"
              placeholder="Cardiology"
              aiFilled={isAi('hcp_specialty')}
              disabled={!!currentInteractionId}
              {...register('hcp_specialty')}
            />
            <TextField
              label="Hospital"
              placeholder="City General Hospital"
              aiFilled={isAi('hcp_hospital')}
              disabled={!!currentInteractionId}
              {...register('hcp_hospital')}
            />
            <TextField
              label="City"
              placeholder="Mumbai"
              aiFilled={isAi('hcp_city')}
              disabled={!!currentInteractionId}
              {...register('hcp_city')}
            />
          </div>
        </fieldset>

        {/* Meeting section */}
        <fieldset className="space-y-3">
          <legend className="text-sm font-semibold text-slate-800">Meeting Details</legend>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <TextField
              label="Interaction Date *"
              type="date"
              aiFilled={isAi('meeting_date')}
              error={errors.meeting_date?.message}
              {...register('meeting_date', { required: 'Date is required' })}
            />
            <SelectField
              label="Interaction Type *"
              options={INTERACTION_TYPES}
              aiFilled={isAi('interaction_type')}
              {...register('interaction_type')}
            />
            <TextField
              label="Duration (minutes)"
              type="number"
              min={0}
              max={1440}
              placeholder="30"
              aiFilled={isAi('duration_minutes')}
              error={errors.duration_minutes?.message}
              {...register('duration_minutes', {
                validate: (v) =>
                  v === '' || (Number(v) >= 0 && Number(v) <= 1440) || 'Must be 0–1440 minutes',
              })}
            />
          </div>
        </fieldset>

        {/* Discussion section */}
        <fieldset className="space-y-3">
          <legend className="text-sm font-semibold text-slate-800">Discussion</legend>
          <TextField
            label="Products Discussed"
            placeholder="Cardiozen, Cardiozen XR (comma-separated)"
            aiFilled={isAi('products')}
            {...register('products')}
          />
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <TextField
              label="Samples Shared"
              placeholder="Cardiozen x5"
              aiFilled={isAi('samples_shared')}
              {...register('samples_shared')}
            />
            <TextField
              label="Brochures Shared"
              placeholder="Clinical data brochure"
              aiFilled={isAi('brochures_shared')}
              {...register('brochures_shared')}
            />
            <TextField
              label="Competitor Mentioned"
              placeholder="Vascunorm"
              aiFilled={isAi('competitor_mentioned')}
              {...register('competitor_mentioned')}
            />
            <SelectField
              label="Sentiment"
              options={SENTIMENTS}
              aiFilled={isAi('sentiment')}
              {...register('sentiment')}
            />
          </div>
        </fieldset>

        {/* Outcome section */}
        <fieldset className="space-y-3">
          <legend className="text-sm font-semibold text-slate-800">Outcome</legend>
          <TextField
            label="Follow-up Date"
            type="date"
            aiFilled={isAi('followup_date')}
            {...register('followup_date')}
          />
          <TextareaField
            label="Interaction Summary"
            placeholder="AI generates this automatically — you can edit it before saving."
            aiFilled={isAi('summary')}
            {...register('summary')}
          />
          <TextareaField
            label="Additional Notes"
            placeholder="Anything else worth remembering…"
            aiFilled={isAi('notes')}
            {...register('notes')}
          />
        </fieldset>
      </form>

      {/* Footer actions */}
      <div className="flex items-center justify-between gap-2 border-t border-slate-100 px-5 py-3">
        <Button variant="ghost" type="button" onClick={onNew}>
          + New
        </Button>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            type="button"
            onClick={() => {
              reset(formValues);
              toast('info', 'Reverted unsaved changes.');
            }}
          >
            Revert
          </Button>
          <Button type="button" loading={saving} onClick={handleSubmit(onSubmit)}>
            {currentInteractionId ? 'Update Interaction' : 'Save Interaction'}
          </Button>
        </div>
      </div>
    </div>
  );
}
