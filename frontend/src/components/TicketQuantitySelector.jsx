import { Minus, Plus } from 'lucide-react';
import { cx } from '../lib/format';

export default function TicketQuantitySelector({ value, min = 1, max, onChange, disabled = false, label = 'Tickets' }) {
  const clamp = (n) => Math.max(min, Math.min(max ?? n, n));
  const btn =
    'flex h-11 w-11 items-center justify-center rounded-xl border border-ink-900/15 bg-white text-ink-900 transition hover:border-brand-500 hover:text-brand-600 disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:border-ink-900/15 disabled:hover:text-ink-900';

  return (
    <div>
      <span id="qty-label" className="mb-1.5 block text-sm font-semibold text-ink-900">
        {label}
      </span>
      <div className="inline-flex items-center gap-2" role="group" aria-labelledby="qty-label">
        <button
          type="button"
          className={btn}
          disabled={disabled || value <= min}
          onClick={() => onChange(clamp(value - 1))}
          aria-label="Decrease ticket quantity"
        >
          <Minus className="h-4 w-4" aria-hidden />
        </button>
        <output
          aria-live="polite"
          aria-label={`${value} tickets selected`}
          className={cx(
            'flex h-11 w-14 items-center justify-center rounded-xl border border-ink-900/10 bg-cream-100 text-base font-bold text-ink-900',
            value >= (max ?? Infinity) && 'border-brand-500/50 text-brand-700',
          )}
        >
          {value}
        </output>
        <button
          type="button"
          className={btn}
          disabled={disabled || value >= (max ?? Infinity)}
          onClick={() => onChange(clamp(value + 1))}
          aria-label="Increase ticket quantity"
        >
          <Plus className="h-4 w-4" aria-hidden />
        </button>
      </div>
      {max !== undefined && value >= max && (
        <p className="mt-1.5 text-[13px] font-medium text-ink-500">
          Maximum available seats selected.
        </p>
      )}
    </div>
  );
}
