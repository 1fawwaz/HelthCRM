/**
 * Form field primitives that integrate with React Hook Form via ref
 * forwarding (register()) and support the AI-filled highlight animation.
 *
 * Accessibility: every label is programmatically associated with its input
 * via htmlFor/id (React useId), and validation errors are announced via
 * aria-invalid + aria-describedby.
 */
import {
  forwardRef,
  useId,
  type InputHTMLAttributes,
  type SelectHTMLAttributes,
  type TextareaHTMLAttributes,
} from 'react';

interface BaseProps {
  label: string;
  error?: string;
  aiFilled?: boolean;
}

function FieldLabel({ id, label, aiFilled }: { id: string; label: string; aiFilled?: boolean }) {
  return (
    <label htmlFor={id} className="label-base">
      {label}
      {aiFilled && <span className="ml-1.5 normal-case text-brand-600">✦ AI</span>}
    </label>
  );
}

function FieldError({ id, error }: { id: string; error?: string }) {
  if (!error) return null;
  return (
    <p id={id} role="alert" className="mt-1 text-xs text-red-600">
      {error}
    </p>
  );
}

type InputProps = BaseProps & InputHTMLAttributes<HTMLInputElement>;

export const TextField = forwardRef<HTMLInputElement, InputProps>(
  ({ label, error, aiFilled, className = '', ...rest }, ref) => {
    const id = useId();
    const errorId = `${id}-error`;
    return (
      <div>
        <FieldLabel id={id} label={label} aiFilled={aiFilled} />
        <input
          ref={ref}
          id={id}
          aria-invalid={!!error}
          aria-describedby={error ? errorId : undefined}
          className={`input-base ${aiFilled ? 'ai-filled' : ''} ${error ? 'border-red-400' : ''} ${className}`}
          {...rest}
        />
        <FieldError id={errorId} error={error} />
      </div>
    );
  },
);
TextField.displayName = 'TextField';

type SelectProps = BaseProps &
  SelectHTMLAttributes<HTMLSelectElement> & {
    options: { value: string; label: string }[];
  };

export const SelectField = forwardRef<HTMLSelectElement, SelectProps>(
  ({ label, error, aiFilled, options, className = '', ...rest }, ref) => {
    const id = useId();
    const errorId = `${id}-error`;
    return (
      <div>
        <FieldLabel id={id} label={label} aiFilled={aiFilled} />
        <select
          ref={ref}
          id={id}
          aria-invalid={!!error}
          aria-describedby={error ? errorId : undefined}
          className={`input-base ${aiFilled ? 'ai-filled' : ''} ${error ? 'border-red-400' : ''} ${className}`}
          {...rest}
        >
          {options.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
        <FieldError id={errorId} error={error} />
      </div>
    );
  },
);
SelectField.displayName = 'SelectField';

type TextareaProps = BaseProps & TextareaHTMLAttributes<HTMLTextAreaElement>;

export const TextareaField = forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ label, error, aiFilled, className = '', ...rest }, ref) => {
    const id = useId();
    const errorId = `${id}-error`;
    return (
      <div>
        <FieldLabel id={id} label={label} aiFilled={aiFilled} />
        <textarea
          ref={ref}
          id={id}
          aria-invalid={!!error}
          aria-describedby={error ? errorId : undefined}
          className={`input-base min-h-[72px] resize-y ${aiFilled ? 'ai-filled' : ''} ${error ? 'border-red-400' : ''} ${className}`}
          {...rest}
        />
        <FieldError id={errorId} error={error} />
      </div>
    );
  },
);
TextareaField.displayName = 'TextareaField';
