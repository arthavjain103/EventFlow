import { useId, useState } from 'react';
import { Eye, EyeOff } from 'lucide-react';
import { cx } from '../lib/format';

const controlClasses =
  'w-full rounded-xl border bg-white px-3.5 text-[15px] text-ink-900 placeholder:text-ink-400 shadow-sm transition ' +
  'focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/25 ' +
  'disabled:cursor-not-allowed disabled:bg-cream-100 disabled:text-ink-500';

export function Field({ label, hint, error, children, htmlFor }) {
  return (
    <div>
      <label htmlFor={htmlFor} className="mb-1.5 block text-sm font-semibold text-ink-900">
        {label}
      </label>
      {children}
      {error ? (
        <p role="alert" className="mt-1.5 text-sm font-medium text-red-600">
          {error}
        </p>
      ) : hint ? (
        <p className="mt-1.5 text-[13px] text-ink-500">{hint}</p>
      ) : null}
    </div>
  );
}

export function FormInput({ label, error, hint, id, className, ...props }) {
  const autoId = useId();
  const inputId = id || autoId;
  return (
    <Field label={label} htmlFor={inputId} error={error} hint={hint}>
      <input
        id={inputId}
        aria-invalid={Boolean(error)}
        className={cx(controlClasses, 'h-11', error && 'border-red-400 focus:border-red-500 focus:ring-red-500/20', className)}
        {...props}
      />
    </Field>
  );
}

export function PasswordInput({ label, error, hint, id, ...props }) {
  const [visible, setVisible] = useState(false);
  const autoId = useId();
  const inputId = id || autoId;
  return (
    <Field label={label} htmlFor={inputId} error={error} hint={hint}>
      <div className="relative">
        <input
          id={inputId}
          type={visible ? 'text' : 'password'}
          autoComplete="current-password"
          aria-invalid={Boolean(error)}
          className={cx(controlClasses, 'h-11 pr-11', error && 'border-red-400 focus:border-red-500 focus:ring-red-500/20')}
          {...props}
        />
        <button
          type="button"
          onClick={() => setVisible((v) => !v)}
          aria-label={visible ? 'Hide password' : 'Show password'}
          aria-pressed={visible}
          className="absolute inset-y-0 right-0 flex w-11 items-center justify-center rounded-r-xl text-ink-500 transition hover:text-ink-900"
        >
          {visible ? <EyeOff className="h-5 w-5" aria-hidden /> : <Eye className="h-5 w-5" aria-hidden />}
        </button>
      </div>
    </Field>
  );
}

export function FormSelect({ label, error, hint, id, className, children, ...props }) {
  const autoId = useId();
  const inputId = id || autoId;
  return (
    <Field label={label} htmlFor={inputId} error={error} hint={hint}>
      <select
        id={inputId}
        aria-invalid={Boolean(error)}
        className={cx(controlClasses, 'h-11', error && 'border-red-400', className)}
        {...props}
      >
        {children}
      </select>
    </Field>
  );
}

export function FormTextarea({ label, error, hint, id, className, rows = 4, ...props }) {
  const autoId = useId();
  const inputId = id || autoId;
  return (
    <Field label={label} htmlFor={inputId} error={error} hint={hint}>
      <textarea
        id={inputId}
        rows={rows}
        aria-invalid={Boolean(error)}
        className={cx(controlClasses, 'py-2.5 leading-relaxed', error && 'border-red-400', className)}
        {...props}
      />
    </Field>
  );
}
