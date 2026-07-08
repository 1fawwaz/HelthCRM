/**
 * FollowUpsPage — pending reminders with one-click complete/cancel.
 */
import { useEffect, useState } from 'react';
import { useAppDispatch, useAppSelector } from '../hooks/redux';
import { fetchFollowUps, updateFollowUpStatus } from '../redux/slices/followUpSlice';
import { useToast } from '../hooks/useToast';
import { Card } from '../components/ui/Card';
import { Spinner } from '../components/ui/Spinner';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import type { FollowUpStatus } from '../types';

const STATUS_COLORS: Record<FollowUpStatus, 'yellow' | 'green' | 'slate'> = {
  pending: 'yellow',
  completed: 'green',
  cancelled: 'slate',
};

export function FollowUpsPage() {
  const dispatch = useAppDispatch();
  const toast = useToast();
  const { items, loading, error } = useAppSelector((s) => s.followUp);
  const [statusFilter, setStatusFilter] = useState<'' | FollowUpStatus>('');

  useEffect(() => {
    void dispatch(fetchFollowUps(statusFilter || undefined));
  }, [dispatch, statusFilter]);

  const setStatus = async (id: string, status: FollowUpStatus) => {
    const action = await dispatch(updateFollowUpStatus({ id, status }));
    if (action.meta.requestStatus === 'fulfilled') toast('success', `Follow-up marked ${status}.`);
    else toast('error', (action.payload as string) ?? 'Update failed.');
  };

  const today = new Date().toISOString().slice(0, 10);

  return (
    <div className="p-4">
      <Card
        title="Follow-ups"
        subtitle="Reminders created manually or by the AI's ScheduleFollowUp tool"
        noPadding
        actions={
          <select
            aria-label="Filter by follow-up status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as '' | FollowUpStatus)}
            className="input-base !w-40"
          >
            <option value="">All statuses</option>
            <option value="pending">Pending</option>
            <option value="completed">Completed</option>
            <option value="cancelled">Cancelled</option>
          </select>
        }
      >
        {loading ? (
          <div className="flex justify-center py-16"><Spinner size="lg" className="text-brand-600" /></div>
        ) : error ? (
          <div className="px-5 py-10 text-center text-sm text-red-600">{error}</div>
        ) : items.length === 0 ? (
          <div className="px-5 py-10 text-center text-sm text-slate-500">No follow-ups yet.</div>
        ) : (
          <ul className="divide-y divide-slate-50">
            {items.map((f) => {
              const overdue = f.status === 'pending' && f.date < today;
              return (
                <li key={f.id} className="flex flex-wrap items-center gap-3 px-5 py-4">
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-slate-900">{f.hcp_name}</span>
                      <Badge color={STATUS_COLORS[f.status]}>{f.status}</Badge>
                      {overdue && <Badge color="red">overdue</Badge>}
                    </div>
                    <p className="mt-0.5 truncate text-sm text-slate-500">
                      {f.notes ?? f.interaction_summary ?? 'Follow-up'}
                    </p>
                  </div>
                  <span className="whitespace-nowrap text-sm font-medium text-slate-700">{f.date}</span>
                  {f.status === 'pending' && (
                    <div className="flex gap-2">
                      <Button variant="secondary" onClick={() => void setStatus(f.id, 'completed')}>
                        ✓ Done
                      </Button>
                      <Button variant="ghost" onClick={() => void setStatus(f.id, 'cancelled')}>
                        Cancel
                      </Button>
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </Card>
    </div>
  );
}
