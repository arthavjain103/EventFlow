import { ChevronLeft, ChevronRight } from 'lucide-react';
import { cx } from '../lib/format';

export default function Pagination({ page, pageSize, total, onPageChange }) {
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  if (totalPages <= 1) {
    return total > 0 ? (
      <p className="text-sm text-ink-500">
        Showing {Math.min(total, pageSize)} of {total}
      </p>
    ) : null;
  }

  const pages = [];
  for (let i = 1; i <= totalPages; i++) {
    if (i === 1 || i === totalPages || Math.abs(i - page) <= 1) pages.push(i);
    else if (pages[pages.length - 1] !== '…') pages.push('…');
  }

  const baseBtn =
    'flex h-10 min-w-10 items-center justify-center rounded-lg px-2 text-sm font-semibold transition disabled:cursor-not-allowed disabled:opacity-40';

  return (
    <nav aria-label="Pagination" className="flex flex-wrap items-center gap-1.5">
      <button
        type="button"
        className={cx(baseBtn, 'border border-ink-900/10 bg-white hover:bg-cream-100')}
        disabled={page <= 1}
        onClick={() => onPageChange(page - 1)}
        aria-label="Previous page"
      >
        <ChevronLeft className="h-4 w-4" aria-hidden />
      </button>
      {pages.map((p, i) =>
        p === '…' ? (
          <span key={`gap-${i}`} className="px-1 text-ink-400" aria-hidden>
            …
          </span>
        ) : (
          <button
            key={p}
            type="button"
            aria-current={p === page ? 'page' : undefined}
            onClick={() => onPageChange(p)}
            className={cx(
              baseBtn,
              p === page ? 'bg-ink-900 text-white shadow-sm' : 'border border-ink-900/10 bg-white text-ink-700 hover:bg-cream-100',
            )}
          >
            {p}
          </button>
        ),
      )}
      <button
        type="button"
        className={cx(baseBtn, 'border border-ink-900/10 bg-white hover:bg-cream-100')}
        disabled={page >= totalPages}
        onClick={() => onPageChange(page + 1)}
        aria-label="Next page"
      >
        <ChevronRight className="h-4 w-4" aria-hidden />
      </button>
      <span className="ml-2 text-sm text-ink-500">
        Page {page} of {totalPages} · {total} results
      </span>
    </nav>
  );
}
