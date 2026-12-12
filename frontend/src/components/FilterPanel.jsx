import { useEffect, useState } from 'react';
import { MapPin, RotateCcw, Search, SlidersHorizontal } from 'lucide-react';
import { CATEGORIES } from '../data/categories';
import { cx } from '../lib/format';
import Button from './Button';

export const EMPTY_FILTERS = {
  q: '',
  venue: '',
  category: '',
  start_date: '',
  end_date: '',
  min_price: '',
  max_price: '',
  sort: 'date',
};

const inputCls =
  'h-11 w-full rounded-xl border border-ink-900/15 bg-white px-3.5 text-[15px] text-ink-900 placeholder:text-ink-400 shadow-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/25';

function Section({ title, children }) {
  return (
    <fieldset>
      <legend className="mb-2.5 text-sm font-bold text-ink-900">{title}</legend>
      {children}
    </fieldset>
  );
}

/**
 * Filter form for the Explore page. Holds a local draft; Apply pushes
 * values to the parent (which persists them in the URL). Category chips
 * apply immediately for a snappier feel.
 */
export default function FilterPanel({ values, onApply, onReset }) {
  const [draft, setDraft] = useState(values);

  useEffect(() => setDraft(values), [values]);

  const set = (key) => (e) => setDraft((d) => ({ ...d, [key]: e.target.value }));

  const pickCategory = (category) => {
    const nextCategory = draft.category === category ? '' : category;
    const next = { ...draft, category: nextCategory };
    setDraft(next);
    onApply(next);
  };

  const submit = (e) => {
    e.preventDefault();
    onApply(draft);
  };

  return (
    <form onSubmit={submit} className="space-y-6 rounded-3xl border border-ink-900/5 bg-white p-5 shadow-card" aria-label="Filter events">
      <div className="flex items-center justify-between">
        <h2 className="flex items-center gap-2 text-base font-extrabold text-ink-900">
          <SlidersHorizontal className="h-4.5 w-4.5 text-brand-500" aria-hidden /> Filters
        </h2>
        <button
          type="button"
          onClick={() => {
            setDraft(EMPTY_FILTERS);
            onReset?.();
          }}
          className="flex items-center gap-1 rounded-lg px-2 py-1 text-sm font-semibold text-ink-500 transition hover:bg-cream-100 hover:text-ink-900"
        >
          <RotateCcw className="h-3.5 w-3.5" aria-hidden /> Reset
        </button>
      </div>

      <Section title="Search">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4.5 w-4.5 -translate-y-1/2 text-ink-400" aria-hidden />
          <label htmlFor="filter-q" className="sr-only">Event name</label>
          <input id="filter-q" type="search" value={draft.q} onChange={set('q')} placeholder="Event name…" className={`${inputCls} pl-10`} />
        </div>
        <div className="relative mt-2.5">
          <MapPin className="pointer-events-none absolute left-3.5 top-1/2 h-4.5 w-4.5 -translate-y-1/2 text-ink-400" aria-hidden />
          <label htmlFor="filter-venue" className="sr-only">Venue</label>
          <input id="filter-venue" type="search" value={draft.venue} onChange={set('venue')} placeholder="Venue or city…" className={`${inputCls} pl-10`} />
        </div>
      </Section>

      <Section title="Category">
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Categories">
          {CATEGORIES.map((c) => {
            const active = draft.category === c.name;
            return (
              <button
                key={c.name}
                type="button"
                aria-pressed={active}
                onClick={() => pickCategory(c.name)}
                className={cx(
                  'rounded-full px-3.5 py-2 text-sm font-semibold transition',
                  active ? 'bg-ink-900 text-white shadow-sm' : 'border border-ink-900/15 bg-white text-ink-700 hover:border-ink-900/40 hover:text-ink-900',
                )}
              >
                {c.name}
              </button>
            );
          })}
        </div>
      </Section>

      <Section title="Date range">
        <div className="grid grid-cols-2 gap-2">
          <div>
            <label htmlFor="filter-start" className="mb-1 block text-xs font-semibold text-ink-500">From</label>
            <input id="filter-start" type="date" value={draft.start_date} onChange={set('start_date')} className={inputCls} />
          </div>
          <div>
            <label htmlFor="filter-end" className="mb-1 block text-xs font-semibold text-ink-500">To</label>
            <input id="filter-end" type="date" value={draft.end_date} onChange={set('end_date')} className={inputCls} />
          </div>
        </div>
      </Section>

      <Section title="Price range (₹)">
        <div className="grid grid-cols-2 gap-2">
          <div>
            <label htmlFor="filter-min" className="mb-1 block text-xs font-semibold text-ink-500">Minimum</label>
            <input id="filter-min" type="number" min="0" inputMode="numeric" value={draft.min_price} onChange={set('min_price')} placeholder="0" className={inputCls} />
          </div>
          <div>
            <label htmlFor="filter-max" className="mb-1 block text-xs font-semibold text-ink-500">Maximum</label>
            <input id="filter-max" type="number" min="0" inputMode="numeric" value={draft.max_price} onChange={set('max_price')} placeholder="Any" className={inputCls} />
          </div>
        </div>
      </Section>

      <Section title="Sort by">
        <label htmlFor="filter-sort" className="sr-only">Sort events</label>
        <select id="filter-sort" value={draft.sort} onChange={set('sort')} className={inputCls}>
          <option value="date">Date — soonest first</option>
          <option value="price-low">Price — low to high</option>
          <option value="price-high">Price — high to low</option>
        </select>
      </Section>

      <Button type="submit" className="w-full">
        Apply filters
      </Button>
    </form>
  );
}
