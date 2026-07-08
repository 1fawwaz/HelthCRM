/**
 * InteractionsPage — searchable, filterable history table.
 * Clicking a row loads the record into the Log Interaction form for editing.
 */
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAppDispatch, useAppSelector } from '../hooks/redux';
import { fetchInteractions, loadInteractionIntoForm } from '../redux/slices/interactionSlice';
import { Badge, sentimentBadgeColor } from '../components/ui/Badge';
import { Card } from '../components/ui/Card';
import { Spinner } from '../components/ui/Spinner';
import { Button } from '../components/ui/Button';
import type { InteractionWithHCP } from '../types';

const TYPE_LABELS: Record<string, string> = {
  in_person: 'In-person',
  virtual: 'Virtual',
  phone_call: 'Phone',
  conference: 'Conference',
  email: 'Email',
};

export function InteractionsPage() {
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const { items, loading, error } = useAppSelector((s) => s.interaction);
  const [typeFilter, setTypeFilter] = useState('');
  const [sentimentFilter, setSentimentFilter] = useState('');
  const [search, setSearch] = useState('');

  useEffect(() => {
    void dispatch(
      fetchInteractions({
        interaction_type: typeFilter || undefined,
        sentiment: sentimentFilter || undefined,
      }),
    );
  }, [dispatch, typeFilter, sentimentFilter]);

  const visible = items.filter((i: InteractionWithHCP) => {
    if (!search) return true;
    const haystack = `${i.hcp.name} ${i.summary ?? ''} ${(i.products ?? []).join(' ')}`.toLowerCase();
    return haystack.includes(search.toLowerCase());
  });

  const openForEdit = (interaction: InteractionWithHCP) => {
    dispatch(loadInteractionIntoForm(interaction));
    navigate('/');
  };

  return (
    <div className="p-4">
      <Card
        title="Interaction History"
        subtitle={`${visible.length} record${visible.length === 1 ? '' : 's'}`}
        noPadding
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <input
              aria-label="Search interactions"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search HCP, product, summary…"
              className="input-base !w-56"
            />
            <select aria-label="Filter by interaction type" value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="input-base !w-36">
              <option value="">All types</option>
              {Object.entries(TYPE_LABELS).map(([v, l]) => (
                <option key={v} value={v}>{l}</option>
              ))}
            </select>
            <select
              aria-label="Filter by sentiment"
              value={sentimentFilter}
              onChange={(e) => setSentimentFilter(e.target.value)}
              className="input-base !w-36"
            >
              <option value="">All sentiment</option>
              <option value="positive">Positive</option>
              <option value="neutral">Neutral</option>
              <option value="negative">Negative</option>
            </select>
          </div>
        }
      >
        {loading ? (
          <div className="flex justify-center py-16"><Spinner size="lg" className="text-brand-600" /></div>
        ) : error ? (
          <div className="px-5 py-10 text-center text-sm text-red-600">{error}</div>
        ) : visible.length === 0 ? (
          <div className="px-5 py-10 text-center text-sm text-slate-500">
            No interactions found. Log one from the Log Interaction screen.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-100 text-xs uppercase tracking-wide text-slate-500">
                  <th className="px-5 py-3">Date</th>
                  <th className="px-5 py-3">HCP</th>
                  <th className="px-5 py-3">Type</th>
                  <th className="px-5 py-3">Products</th>
                  <th className="px-5 py-3">Sentiment</th>
                  <th className="px-5 py-3">Source</th>
                  <th className="px-5 py-3">Summary</th>
                  <th className="px-5 py-3" />
                </tr>
              </thead>
              <tbody>
                {visible.map((i) => (
                  <tr key={i.id} className="border-b border-slate-50 hover:bg-slate-50">
                    <td className="whitespace-nowrap px-5 py-3">{i.meeting_date}</td>
                    <td className="px-5 py-3">
                      <div className="font-medium text-slate-900">{i.hcp.name}</div>
                      <div className="text-xs text-slate-500">{i.hcp.specialty ?? '—'}</div>
                    </td>
                    <td className="whitespace-nowrap px-5 py-3">{TYPE_LABELS[i.interaction_type]}</td>
                    <td className="max-w-[160px] truncate px-5 py-3">{(i.products ?? []).join(', ') || '—'}</td>
                    <td className="px-5 py-3">
                      {i.sentiment ? <Badge color={sentimentBadgeColor(i.sentiment)}>{i.sentiment}</Badge> : '—'}
                    </td>
                    <td className="px-5 py-3">
                      <Badge color={i.source === 'ai_chat' ? 'blue' : 'slate'}>
                        {i.source === 'ai_chat' ? '✦ AI' : 'Manual'}
                      </Badge>
                    </td>
                    <td className="max-w-[280px] truncate px-5 py-3 text-slate-600">{i.summary ?? '—'}</td>
                    <td className="px-5 py-3">
                      <Button variant="secondary" onClick={() => openForEdit(i)}>Open</Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
