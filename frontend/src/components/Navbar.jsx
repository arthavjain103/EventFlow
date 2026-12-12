import { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { LayoutDashboard, LogOut, Menu, Ticket, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { initials } from '../lib/format';
import { cx } from '../lib/format';

export function Logo() {
  return (
    <Link to="/" className="flex items-center gap-2.5" aria-label="EventFlow home">
      <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-ink-900 text-white shadow-sm">
        <Ticket className="h-5 w-5" aria-hidden />
      </span>
      <span className="text-lg font-extrabold tracking-tight text-ink-900">
        Event<span className="text-brand-600">Flow</span>
      </span>
    </Link>
  );
}

const linkClasses = ({ isActive }) =>
  cx(
    'rounded-lg px-3 py-2 text-sm font-semibold transition',
    isActive ? 'text-brand-600' : 'text-ink-700 hover:bg-ink-900/5 hover:text-ink-900',
  );

export default function Navbar() {
  const { user, isAdmin, logout } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    setMobileOpen(false);
    toast.success('You have been logged out. See you at the next event!');
    navigate('/');
  };

  const closeMobile = () => setMobileOpen(false);

  const navLinks = (
    <>
      <NavLink to="/events" className={linkClasses} onClick={closeMobile}>
        Explore Events
      </NavLink>
      <NavLink to={{ pathname: '/', hash: '#categories' }} className={linkClasses} onClick={closeMobile}>
        Categories
      </NavLink>
      {user && (
        <NavLink to="/my-bookings" className={linkClasses} onClick={closeMobile}>
          My Bookings
        </NavLink>
      )}
      {isAdmin && (
        <NavLink to="/admin" className={linkClasses} onClick={closeMobile}>
          Admin
        </NavLink>
      )}
    </>
  );

  return (
    <header className="sticky top-0 z-50 border-b border-ink-900/10 bg-cream-50/90 backdrop-blur">
      <div className="mx-auto flex h-16 w-full max-w-7xl items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
        <Logo />

        <nav aria-label="Primary" className="hidden items-center gap-1 md:flex">
          {navLinks}
        </nav>

        <div className="hidden items-center gap-2 md:flex">
          {user ? (
            <>
              <span className="flex items-center gap-2 rounded-full border border-ink-900/10 bg-white py-1.5 pl-1.5 pr-3 text-sm font-semibold text-ink-900">
                <span className="flex h-7 w-7 items-center justify-center rounded-full bg-ink-900 text-xs font-bold text-white" aria-hidden>
                  {initials(user.name)}
                </span>
                {user.name.split(' ')[0]}
                {isAdmin && <LayoutDashboard className="h-3.5 w-3.5 text-brand-500" aria-hidden />}
              </span>
              <button
                type="button"
                onClick={handleLogout}
                className="flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-semibold text-ink-700 transition hover:bg-ink-900/5 hover:text-ink-900"
              >
                <LogOut className="h-4 w-4" aria-hidden /> Log out
              </button>
            </>
          ) : (
            <>
              <Link
                to="/login"
                className="rounded-lg px-3 py-2 text-sm font-semibold text-ink-700 transition hover:bg-ink-900/5 hover:text-ink-900"
              >
                Log in
              </Link>
              <Link
                to="/register"
                className="rounded-lg bg-ink-900 px-4 py-2.5 text-sm font-bold text-white shadow-sm transition hover:bg-brand-600 active:scale-[0.98]"
              >
                Sign Up
              </Link>
            </>
          )}
        </div>

        <button
          type="button"
          className="rounded-lg p-2 text-ink-900 transition hover:bg-ink-900/5 md:hidden"
          aria-expanded={mobileOpen}
          aria-label={mobileOpen ? 'Close menu' : 'Open menu'}
          onClick={() => setMobileOpen((v) => !v)}
        >
          {mobileOpen ? <X className="h-6 w-6" aria-hidden /> : <Menu className="h-6 w-6" aria-hidden />}
        </button>
      </div>

      {mobileOpen && (
        <div className="border-t border-ink-900/10 bg-cream-50 px-4 pb-5 pt-3 md:hidden">
          <nav aria-label="Mobile" className="flex flex-col gap-1">
            {navLinks}
          </nav>
          <div className="mt-4 flex gap-2">
            {user ? (
              <button
                type="button"
                onClick={handleLogout}
                className="flex h-11 flex-1 items-center justify-center gap-2 rounded-xl border border-ink-900/15 bg-white text-sm font-semibold text-ink-900"
              >
                <LogOut className="h-4 w-4" aria-hidden /> Log out ({user.email})
              </button>
            ) : (
              <>
                <Link
                  to="/login"
                  onClick={closeMobile}
                  className="flex h-11 flex-1 items-center justify-center rounded-xl border border-ink-900/15 bg-white text-sm font-semibold text-ink-900"
                >
                  Log in
                </Link>
                <Link
                  to="/register"
                  onClick={closeMobile}
                  className="flex h-11 flex-1 items-center justify-center rounded-xl bg-ink-900 text-sm font-bold text-white"
                >
                  Sign Up
                </Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
