import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogIn } from 'lucide-react';
import AuthLayout from './AuthLayout';
import Button from '../components/Button';
import { FormInput, PasswordInput } from '../components/Forms';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

const DEMO_USER = { email: 'demo@eventflow.app', password: 'User@1234' };
const DEMO_ADMIN = { email: 'admin@eventflow.app', password: 'Admin@1234' };

export default function Login() {
  const { login } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from?.pathname;

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const validate = () => {
    const next = {};
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) next.email = 'Enter a valid email address.';
    if (!password) next.password = 'Enter your password.';
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const destinationFor = (user) => {
    if (from && from !== '/login') return from;
    return user?.role === 'admin' ? '/admin' : '/events';
  };

  const submit = async (e) => {
    e.preventDefault();
    setFormError('');
    if (!validate()) return;
    setSubmitting(true);
    try {
      const user = await login(email.trim(), password);
      toast.success(`Welcome back, ${user.name.split(' ')[0]}!`);
      navigate(destinationFor(user), { replace: true });
    } catch (err) {
      setFormError(err.message || 'Could not log in. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (demo) => {
    setEmail(demo.email);
    setPassword(demo.password);
    setErrors({});
    setFormError('');
  };

  return (
    <AuthLayout
      title="Welcome back"
      subtitle="Log in to book tickets, manage your bookings and pick up right where you left off."
    >
      <form onSubmit={submit} noValidate className="max-w-md space-y-4">
        {formError && (
          <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800">
            {formError}
          </div>
        )}
        <FormInput
          label="Email"
          type="email"
          autoComplete="email"
          placeholder="you@example.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          error={errors.email}
        />
        <PasswordInput
          label="Password"
          placeholder="Your password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={errors.password}
        />
        <Button type="submit" size="lg" loading={submitting} className="w-full">
          <LogIn className="h-4.5 w-4.5" aria-hidden /> Log in
        </Button>
        <p className="text-center text-sm text-ink-500">
          New to EventFlow?{' '}
          <Link to="/register" className="font-bold text-brand-600 hover:text-brand-700 hover:underline">
            Create an account
          </Link>
        </p>
      </form>

      <div className="mt-8 max-w-md rounded-2xl border border-dashed border-ink-900/20 bg-white/60 p-4">
        <p className="text-sm font-bold text-ink-900">Explore with demo accounts</p>
        <p className="mt-1 text-[13px] leading-relaxed text-ink-500">
          Seeded by <code className="rounded bg-cream-200 px-1 py-0.5 text-xs">backend/scripts/seed_demo.py</code> —
          filling a demo only pre-fills the form; login still goes through the real API.
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          <Button type="button" variant="outline" size="sm" onClick={() => fillDemo(DEMO_USER)}>
            Use demo user
          </Button>
          <Button type="button" variant="outline" size="sm" onClick={() => fillDemo(DEMO_ADMIN)}>
            Use demo admin
          </Button>
        </div>
      </div>
    </AuthLayout>
  );
}
