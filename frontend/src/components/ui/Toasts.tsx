/**
 * Toast stack — reads from uiSlice, auto-dismisses after 4.5s.
 */
import { useEffect } from 'react';
import { useAppDispatch, useAppSelector } from '../../hooks/redux';
import { removeToast } from '../../redux/slices/uiSlice';
import type { Toast } from '../../types';

const styles: Record<Toast['type'], string> = {
  success: 'border-green-200 bg-green-50 text-green-800',
  error: 'border-red-200 bg-red-50 text-red-800',
  info: 'border-brand-200 bg-brand-50 text-brand-800',
};

const icons: Record<Toast['type'], string> = {
  success: '✓',
  error: '✕',
  info: 'ℹ',
};

function ToastItem({ toast }: { toast: Toast }) {
  const dispatch = useAppDispatch();

  useEffect(() => {
    const t = setTimeout(() => dispatch(removeToast(toast.id)), 4500);
    return () => clearTimeout(t);
  }, [dispatch, toast.id]);

  return (
    <div
      role="alert"
      className={`pointer-events-auto flex w-80 animate-fade-in-up items-start gap-2 rounded-lg
        border p-3 text-sm shadow-lg ${styles[toast.type]}`}
    >
      <span className="font-bold">{icons[toast.type]}</span>
      <span className="flex-1">{toast.message}</span>
      <button
        onClick={() => dispatch(removeToast(toast.id))}
        className="text-current/60 hover:text-current"
        aria-label="Dismiss"
      >
        ✕
      </button>
    </div>
  );
}

export function Toasts() {
  const toasts = useAppSelector((s) => s.ui.toasts);
  return (
    <div className="pointer-events-none fixed bottom-4 right-4 z-50 flex flex-col gap-2">
      {toasts.map((t) => (
        <ToastItem key={t.id} toast={t} />
      ))}
    </div>
  );
}
