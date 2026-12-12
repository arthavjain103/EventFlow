import { Loader2 } from 'lucide-react';
import { cx } from '../lib/format';

const VARIANTS = {
  primary: 'bg-ink-900 text-white shadow-sm hover:bg-brand-600 active:bg-brand-700 disabled:bg-ink-900/50',
  secondary: 'bg-ink-700 text-white shadow-sm hover:bg-ink-900 disabled:bg-ink-700/60',
  outline: 'border border-ink-900/15 bg-white text-ink-900 hover:border-ink-900/30 hover:bg-cream-100 disabled:opacity-50',
  ghost: 'text-ink-700 hover:bg-ink-900/5 hover:text-ink-900 disabled:opacity-50',
  danger: 'bg-red-600 text-white shadow-sm hover:bg-red-700 disabled:bg-red-600/60',
  dangerOutline: 'border border-red-200 bg-white text-red-700 hover:bg-red-50 disabled:opacity-50',
};

const SIZES = {
  sm: 'h-9 px-3.5 text-sm rounded-lg gap-1.5',
  md: 'h-11 px-5 text-sm rounded-xl gap-2',
  lg: 'h-12 px-6 text-base rounded-xl gap-2',
};

export default function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  className,
  children,
  disabled,
  ...props
}) {
  return (
    <button
      type="button"
      disabled={disabled || loading}
      className={cx(
        'inline-flex select-none items-center justify-center font-semibold transition',
        'disabled:cursor-not-allowed [&:not(:disabled)]:active:scale-[0.98]',
        VARIANTS[variant] || VARIANTS.primary,
        SIZES[size] || SIZES.md,
        className,
      )}
      {...props}
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin" aria-hidden />}
      {children}
    </button>
  );
}
