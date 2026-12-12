import { useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Check, UserPlus, X } from 'lucide-react';
import AuthLayout from './AuthLayout';
import Button from '../components/Button';
import { FormInput, PasswordInput } from '../components/Forms';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { cx } from '../lib/format';

const RULES = [
  { label: 'At least 8 characters', test: (p) => p.length >= 8 },
  { label: 'One uppercase letter', test: (p) => /[A-Z]/.test(p) },
  { label: 'One lowercase letter', test: (p) => /[a-z]/.test(p) },
  { label: 'One digit', test: (p) => /\d/.test(p) },
  { label: 'One special character (!@#$%^&*)', test: (p) => /[!@#$%^&*(),.?":{}|<>]/.test(p) },
];

export default function Register() {
  const { register, login } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const ruleResults = useMemo(() => RULES.map((r) => ({ ...r, ok: r.test(password) })), [password]);

  const validate = () => {
    const next = {};
    if (name.trim().length < 2) next.name = 'Please enter your full name (at least 2 characters).';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) next.email = 'Enter a valid email address.';
    const failedRule = ruleResults.find((r) => !r.ok);
    if (failedRule) next.password = `Password needs: ${failedRule.label.toLowerCase()}.`;
    if (confirm !== password) next.confirm = 'Passwords do not match.';
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const submit = async (e) => {
    e.preventDefault();
    setFormError('');
    if (!validate()) return;
    setSubmitting(true);
    try {
      const created = await register({ name: name.trim(), email: email.trim(), password });
      // Register returns no token; log in immediately with the same credentials.
      try {
        const user = await login(email.trim(), password);
        toast.success(`Account created — welcome to EventFlow, ${user.name.split(' ')[0]}!`);
        navigate(user.role === 'admin' ? '/admin' : '/events', { replace: true });
      } catch {
        toast.success(`Account created for ${created.email}. Please log in.`);
        navigate('/login', { replace: true });
      }
    } catch (err) {
      if (err.code === 'EMAIL_ALREADY_EXISTS') {
        setErrors((prev) => ({ ...prev, email: err.message }));
      }
      setFormError(err.message || 'Could not create your account. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout
      title="Create your account"
      subtitle="One account for discovery, booking and managing your tickets — free forever."
    >
      <form onSubmit={submit} noValidate className="max-w-md space-y-4">
        {formError && (
          <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800">
            {formError}
          </div>
        )}
        <FormInput
          label="Full name"
          type="text"
          autoComplete="name"
          placeholder="Aarav Sharma"
          value={name}
          onChange={(e) => setName(e.target.value)}
          error={errors.name}
        />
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
          autoComplete="new-password"
          placeholder="Create a strong password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={errors.password}
        />
        <ul className="grid grid-cols-1 gap-1 text-[13px] sm:grid-cols-2" aria-label="Password requirements">
          {ruleResults.map((r) => (
            <li key={r.label} className={cx('flex items-center gap-1.5 font-medium', r.ok ? 'text-emerald-700' : 'text-ink-400')}>
              {r.ok ? <Check className="h-3.5 w-3.5" aria-hidden /> : <X className="h-3.5 w-3.5" aria-hidden />}
              {r.label}
            </li>
          ))}
        </ul>
        <PasswordInput
          label="Confirm password"
          autoComplete="new-password"
          placeholder="Repeat your password"
          value={confirm}
          onChange={(e) => setConfirm(e.target.value)}
          error={errors.confirm}
        />
        <Button type="submit" size="lg" loading={submitting} className="w-full">
          <UserPlus className="h-4.5 w-4.5" aria-hidden /> Create account
        </Button>
        <p className="text-center text-sm text-ink-500">
          Already have an account?{' '}
          <Link to="/login" className="font-bold text-brand-600 hover:text-brand-700 hover:underline">
            Log in
          </Link>
        </p>
      </form>
    </AuthLayout>
  );
}
