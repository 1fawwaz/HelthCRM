/**
 * AppLayout — enterprise shell: sidebar navigation + header + routed content.
 */
import { NavLink, Outlet } from 'react-router-dom';
import { useAppSelector } from '../hooks/redux';
import { Toasts } from '../components/ui/Toasts';

const NAV_ITEMS = [
  { to: '/', label: 'Log Interaction', icon: '✎', end: true },
  { to: '/interactions', label: 'Interactions', icon: '☰' },
  { to: '/hcps', label: 'HCP Directory', icon: '⚕' },
  { to: '/followups', label: 'Follow-ups', icon: '⏰' },
];

export function AppLayout() {
  const user = useAppSelector((s) => s.auth.user);

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50">
      {/* Sidebar */}
      <aside className="hidden w-60 flex-shrink-0 flex-col border-r border-slate-200 bg-white md:flex">
        <div className="flex items-center gap-2.5 border-b border-slate-100 px-5 py-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 font-bold text-white">
            Rx
          </div>
          <div>
            <div className="text-sm font-bold text-slate-900">PharmaCRM</div>
            <div className="text-[11px] text-slate-500">HCP Module · AI-First</div>
          </div>
        </div>

        <nav className="flex-1 space-y-1 px-3 py-4">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-brand-50 text-brand-700'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                }`
              }
            >
              <span className="w-4 text-center">{item.icon}</span>
              {item.label}
            </NavLink>
          ))}
        </nav>

        {user && (
          <div className="border-t border-slate-100 px-5 py-4">
            <div className="text-sm font-semibold text-slate-900">{user.name}</div>
            <div className="text-xs text-slate-500">
              {user.role} · {user.territory}
            </div>
          </div>
        )}
      </aside>

      {/* Main */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Mobile top bar */}
        <header className="flex items-center gap-3 border-b border-slate-200 bg-white px-4 py-3 md:hidden">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-sm font-bold text-white">
            Rx
          </div>
          <span className="text-sm font-bold">PharmaCRM</span>
          <nav className="ml-auto flex gap-1 overflow-x-auto">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `rounded-md px-2 py-1 text-xs font-medium ${
                    isActive ? 'bg-brand-50 text-brand-700' : 'text-slate-600'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        </header>

        <main className="min-h-0 flex-1 overflow-y-auto">
          <Outlet />
        </main>
      </div>

      <Toasts />
    </div>
  );
}
