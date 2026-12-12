import { cx } from '../lib/format';

/**
 * Responsive table: real <table> on sm+, stacked cards on mobile
 * (each cell shows its column label via data-label).
 * columns: [{ key, label, render(row), className?, align? }]
 */
export default function DataTable({ columns, rows, rowKey = (r) => r.id, caption }) {
  const th = 'px-4 py-3 text-left text-xs font-bold uppercase tracking-wider text-ink-500';
  const td = 'px-4 py-3.5 text-sm text-ink-700 max-sm:block max-sm:px-0 max-sm:py-1';

  return (
    <div className="overflow-hidden rounded-3xl border border-ink-900/5 bg-white shadow-card">
      <div className="overflow-x-auto max-sm:overflow-x-visible">
        <table className="w-full min-w-[720px] border-collapse max-sm:min-w-0 max-sm:block">
          {caption && <caption className="sr-only">{caption}</caption>}
          <thead className="border-b border-ink-900/10 bg-cream-100/70 max-sm:hidden">
            <tr>
              {columns.map((col) => (
                <th key={col.key} scope="col" className={cx(th, col.align === 'right' && 'text-right', col.className)}>
                  {col.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-ink-900/5 max-sm:block max-sm:divide-y-0">
            {rows.map((row) => (
              <tr key={rowKey(row)} className="transition hover:bg-cream-50 max-sm:block max-sm:border-b max-sm:border-ink-900/10 max-sm:p-4">
                {columns.map((col) => (
                  <td
                    key={col.key}
                    data-label={col.label}
                    className={cx(td, col.align === 'right' && 'sm:text-right', col.className)}
                  >
                    <span className="mb-0.5 hidden text-xs font-bold uppercase tracking-wider text-ink-400 max-sm:block">
                      {col.label}
                    </span>
                    {col.render ? col.render(row) : row[col.key]}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function RowActions({ children }) {
  return <div className="flex flex-wrap items-center gap-1.5 sm:justify-end">{children}</div>;
}

export function IconActionButton({ label, onClick, danger = false, children }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={label}
      title={label}
      className={cx(
        'flex h-9 min-w-9 items-center justify-center gap-1 rounded-lg px-2 text-sm font-semibold transition',
        danger
          ? 'text-red-600 hover:bg-red-50'
          : 'text-ink-700 hover:bg-cream-200 hover:text-ink-900',
      )}
    >
      {children}
      <span className="sr-only">{label}</span>
    </button>
  );
}
