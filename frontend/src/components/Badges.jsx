import { cx } from '../lib/format';

export function StatusBadge({ status, className }) {
  const normalized = String(status || '').toLowerCase();
  const styles = {
    confirmed: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20',
    cancelled: 'bg-red-50 text-red-700 ring-red-600/20',
    soldout: 'bg-ink-900 text-white ring-ink-900',
    started: 'bg-amber-50 text-amber-800 ring-amber-600/25',
    live: 'bg-brand-500 text-white ring-brand-600',
  };
  const labels = {
    confirmed: 'Confirmed',
    cancelled: 'Cancelled',
    soldout: 'Sold Out',
    started: 'Started',
    live: 'Live',
  };
  const key = normalized.replace(/\s+/g, '');
  return (
    <span
      className={cx(
        'inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-bold ring-1 ring-inset',
        styles[key] || 'bg-cream-200 text-ink-700 ring-ink-900/10',
        className,
      )}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current" aria-hidden />
      {labels[key] || status}
    </span>
  );
}

export function CategoryChip({ children, className }) {
  return (
    <span
      className={cx(
        'inline-flex items-center rounded-full bg-ink-950/70 px-3 py-1 text-xs font-bold text-white backdrop-blur-sm',
        className,
      )}
    >
      {children}
    </span>
  );
}
