import { Link, Navigate, useLocation } from 'react-router-dom';
import { Loader2, ShieldAlert } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import Button from './Button';

export function ProtectedRoute({ children, adminOnly = false }) {
  const { user, isAdmin, checking } = useAuth();
  const location = useLocation();

  if (checking) {
    return (
      <div className="flex min-h-[50vh] items-center justify-center" role="status" aria-label="Checking your session">
        <Loader2 className="h-8 w-8 animate-spin text-brand-500" aria-hidden />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  if (adminOnly && !isAdmin) {
    return (
      <div className="mx-auto flex w-full max-w-xl flex-col items-center px-4 py-20 text-center">
        <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-red-50 text-red-500">
          <ShieldAlert className="h-8 w-8" aria-hidden />
        </div>
        <h1 className="mt-5 text-2xl font-extrabold text-ink-900">Admin access required</h1>
        <p className="mt-2 text-sm leading-relaxed text-ink-500">
          This area is for administrators only. Your account ({user.email}) has the “{user.role}”
          role, so the admin dashboard is not available to you.
        </p>
        <Link to="/events" className="mt-6">
          <Button>Back to exploring events</Button>
        </Link>
      </div>
    );
  }

  return children;
}
