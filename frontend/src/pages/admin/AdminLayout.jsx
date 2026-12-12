import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  CalendarPlus,
  LayoutDashboard,
  LayoutList,
  LogOut,
  MousePointerClick,
  Ticket,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { initials } from '../../lib/format';
import { cx } from '../../lib/format';

const LINKS = [
  { to: '/admin', label: 'Overview', Icon: LayoutDashboard, end: true },
  { to: '/admin/events', label: 'Manage Events', Icon: LayoutList },
  { to: '/admin/events/new', label: 'Add Event', Icon: CalendarPlus },
  { to: '/admin/bookings', label: 'Manage Bookings', Icon: MousePointerClick },
];

const linkCls = ({ isActive }) =>
  cx(
    'flex items-center gap-2.5 rounded-xl px-3.5 py-2.5 text-sm font-semibold transition',
    isActive ? 'bg-ink-900 text-white shadow-sm' : 'text-ink-700 hover:bg-cream-200 hover:text-ink-900',
  );

const mobileLinkCls = ({ isActive }) =>
  cx(
    'flex shrink-0 items-center gap-1.5 rounded-full px-3.5 py-2 text-sm font-semibold transition',
    isActive ? 'bg-ink-900 text-white shadow-sm' : 'border border-ink-900/15 bg-white text-ink-700',
  );

export default function AdminLayout() {
  const { user, logout } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    toast.success('You have been logged out.');
    navigate('/');
  };

  return (
    <div className="mx-auto flex w-full max-w-[1400px] flex-1 items-start gap-6 px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
      <aside className="sticky top-24 hidden w-64 shrink-0 flex-col rounded-3xl border border-ink-900/5 bg-white p-4 shadow-card lg:flex" aria-label="Admin navigation">
        <div className="flex items-center gap-3 px-2 pb-4 pt-1">
          <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-ink-900 text-white">
            <Ticket className="h-5 w-5" aria-hidden />
          </span>
          <div className="min-w-0">
            <p className="truncate text-sm font-extrabold text-ink-900">{user?.name || 'Admin'}</p>
            <p className="truncate text-xs text-ink-500">{user?.email}</p>
          </div>
        </div>
        <nav className="flex flex-col gap-1">
          {LINKS.map(({ to, label, Icon, end }) => (
            <NavLink key={to} to={to} end={end} className={linkCls}>
              <Icon className="h-4.5 w-4.5" aria-hidden /> {label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto border-t border-ink-900/10 pt-3">
          <Link
            to="/events"
            className="flex items-center gap-2.5 rounded-xl px-3.5 py-2.5 text-sm font-semibold text-ink-700 transition hover:bg-cream-200 hover:text-ink-900"
          >
            View customer site
          </Link>
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center gap-2.5 rounded-xl px-3.5 py-2.5 text-sm font-semibold text-red-600 transition hover:bg-red-50"
          >
            <LogOut className="h-4.5 w-4.5" aria-hidden /> Logout
          </button>
        </div>
      </aside>

      <div className="min-w-0 flex-1">
        <div className="mb-5 flex items-center gap-2 overflow-x-auto pb-1 no-scrollbar lg:hidden" role="navigation" aria-label="Admin navigation">
          {LINKS.map(({ to, label, Icon, end }) => (
            <NavLink key={to} to={to} end={end} className={mobileLinkCls}>
              <Icon className="h-4 w-4" aria-hidden /> {label}
            </NavLink>
          ))}
          <button
            type="button"
            onClick={handleLogout}
            className="flex shrink-0 items-center gap-1.5 rounded-full border border-red-200 bg-white px-3.5 py-2 text-sm font-semibold text-red-600"
          >
            <LogOut className="h-4 w-4" aria-hidden /> Logout
          </button>
        </div>
        <div className="mb-5 hidden items-center gap-3 lg:flex">
          <span className="flex h-9 w-9 items-center justify-center rounded-full bg-ink-900 text-xs font-bold text-white" aria-hidden>
            {initials(user?.name || 'A')}
          </span>
          <div>
            <h1 className="text-lg font-extrabold leading-tight text-ink-900">Admin dashboard</h1>
            <p className="text-sm text-ink-500">Signed in as {user?.email}</p>
          </div>
        </div>
        <Outlet />
      </div>
    </div>
  );
}
