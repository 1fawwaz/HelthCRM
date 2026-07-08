/**
 * HCPsPage — HCP directory cards with relationship stats and search.
 */
import { useEffect } from 'react';
import { useAppDispatch, useAppSelector } from '../hooks/redux';
import { fetchHCPs, setHCPSearch } from '../redux/slices/hcpSlice';
import { Card } from '../components/ui/Card';
import { Spinner } from '../components/ui/Spinner';
import { Badge } from '../components/ui/Badge';

export function HCPsPage() {
  const dispatch = useAppDispatch();
  const { items, loading, error, search } = useAppSelector((s) => s.hcp);

  useEffect(() => {
    const t = setTimeout(() => void dispatch(fetchHCPs(search || undefined)), 250);
    return () => clearTimeout(t);
  }, [dispatch, search]);

  return (
    <div className="space-y-4 p-4">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-bold text-slate-900">HCP Directory</h1>
        <input
          aria-label="Search HCP directory"
          value={search}
          onChange={(e) => dispatch(setHCPSearch(e.target.value))}
          placeholder="Search name, specialty, hospital, city…"
          className="input-base !w-80"
        />
      </div>

      {loading ? (
        <div className="flex justify-center py-16"><Spinner size="lg" className="text-brand-600" /></div>
      ) : error ? (
        <div className="py-10 text-center text-sm text-red-600">{error}</div>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {items.map((hcp) => (
            <Card key={hcp.id}>
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="font-semibold text-slate-900">{hcp.name}</h3>
                  <p className="text-sm text-slate-500">{hcp.specialty ?? 'Specialty unknown'}</p>
                </div>
                <Badge color="blue">{hcp.total_interactions} visits</Badge>
              </div>
              <dl className="mt-3 space-y-1 text-sm text-slate-600">
                <div className="flex justify-between">
                  <dt className="text-slate-400">Hospital</dt>
                  <dd>{hcp.hospital ?? '—'}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-slate-400">City</dt>
                  <dd>{hcp.city ?? '—'}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-slate-400">Last visit</dt>
                  <dd>{hcp.last_interaction_date ?? 'Never'}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-slate-400">Next follow-up</dt>
                  <dd>{hcp.last_followup_date ?? '—'}</dd>
                </div>
              </dl>
            </Card>
          ))}
          {items.length === 0 && (
            <p className="col-span-full py-10 text-center text-sm text-slate-500">No HCPs found.</p>
          )}
        </div>
      )}
    </div>
  );
}
