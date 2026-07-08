import type { ReactNode } from 'react';

interface BadgeProps {
  color?: 'blue' | 'green' | 'red' | 'yellow' | 'slate';
  children: ReactNode;
}

const colors = {
  blue: 'bg-brand-50 text-brand-700 ring-brand-600/20',
  green: 'bg-green-50 text-green-700 ring-green-600/20',
  red: 'bg-red-50 text-red-700 ring-red-600/20',
  yellow: 'bg-yellow-50 text-yellow-800 ring-yellow-600/20',
  slate: 'bg-slate-100 text-slate-700 ring-slate-500/20',
};

export function Badge({ color = 'slate', children }: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${colors[color]}`}
    >
      {children}
    </span>
  );
}

export function sentimentBadgeColor(sentiment: string | null): BadgeProps['color'] {
  if (sentiment === 'positive') return 'green';
  if (sentiment === 'negative') return 'red';
  if (sentiment === 'neutral') return 'yellow';
  return 'slate';
}
