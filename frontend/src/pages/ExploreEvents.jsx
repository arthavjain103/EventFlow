import { useCallback, useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { SlidersHorizontal } from 'lucide-react';
import EventCard from '../components/EventCard';
import FilterPanel, { EMPTY_FILTERS } from '../components/FilterPanel';
import { EmptyState, ErrorState, SkeletonGrid } from '../components/States';
import { useAuth } from '../context/AuthContext';
import { api } from '../lib/api';
import { parseRupeesToPaise } from '../lib/format';
import { cx } from '../lib/format';

export default function ExploreEvents() {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);

  const filters = useMemo(
    () => ({
      q: searchParams.get('q') || '',
      venue: searchParams.get('venue') || '',
      category: searchParams.get('category') || '',
      start_date: searchParams.get('start_date') || '',
      end_date: searchParams.get('end_date') || '',
      min_price: searchParams.get('min_price') || '',
      max_price: searchParams.get('max_price') || '',
      sort: searchParams.get('sort') || 'date',
    }),
    [searchParams],
  );

  const applyFilters = useCallback(
    (next) => {
      const params = new URLSearchParams();
      Object.entries(next).forEach(([key, value]) => {
        if (value) params.set(key, value);
      });
      setSearchParams(params, { replace: true });
      setMobileFiltersOpen(false);
    },
    [setSearchParams],
  );

  const resetFilters = useCallback(() => {
    setSearchParams({}, { replace: true });
  }, [setSearchParams]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      setError(null);
      try {
        const minPaise = filters.min_price ? parseRupeesToPaise(filters.min_price) : undefined;
        const maxPaise = filters.max_price ? parseRupeesToPaise(filters.max_price) : undefined;
        const params = {
          q: filters.q || undefined,
          venue: filters.venue || undefined,
          category: filters.category || undefined,
          start_date: filters.start_date || undefined,
          end_date: filters.end_date || undefined,
          min_price: Number.isFinite(minPaise) ? minPaise : undefined,
          max_price: Number.isFinite(maxPaise) ? maxPaise : undefined,
          limit: 100,
          offset: 0,
        };
        const hasBackendFilters = Object.values(params).some(
          (v) => v !== undefined && v !== 100 && v !== 0,
        );
        const data = hasBackendFilters
          ? await api.events.search(params)
          : await api.events.list({ limit: 100, offset: 0 });
        if (!cancelled) setEvents(Array.isArray(data) ? data : []);
      } catch (err) {
        if (!cancelled) setError(err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [filters, reloadKey]);

  const visibleEvents = useMemo(() => {
    const list = [...events];
    if (filters.sort === 'price-low') list.sort((a, b) => a.ticket_price - b.ticket_price);
    else if (filters.sort === 'price-high') list.sort((a, b) => b.ticket_price - a.ticket_price);
    else list.sort((a, b) => new Date(a.starts_at) - new Date(b.starts_at));
    return list;
  }, [events, filters.sort]);

  const retry = () => setReloadKey((k) => k + 1);

  return (
    <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6 lg:px-8 lg:py-10">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-ink-900 sm:text-4xl">
            {user ? `Welcome back, ${user.name.split(' ')[0]}` : 'Explore events'}
          </h1>
          <p className="mt-1.5 text-ink-500">
            {user ? 'Pick up where you left off — here\u2019s what\u2019s coming up.' : 'Find your next night out. Filters update instantly via the URL.'}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <label htmlFor="toolbar-sort" className="text-sm font-semibold text-ink-500">
            Sort
          </label>
          <select
            id="toolbar-sort"
            value={filters.sort}
            onChange={(e) => applyFilters({ ...filters, sort: e.target.value })}
            className="h-10 rounded-xl border border-ink-900/15 bg-white px-3 text-sm font-semibold text-ink-900 shadow-sm focus:border-brand-500 focus:outline-none"
          >
            <option value="date">Date</option>
            <option value="price-low">Price: low to high</option>
            <option value="price-high">Price: high to low</option>
          </select>
          <button
            type="button"
            onClick={() => setMobileFiltersOpen((v) => !v)}
            aria-expanded={mobileFiltersOpen}
            className="flex h-10 items-center gap-2 rounded-xl border border-ink-900/15 bg-white px-3.5 text-sm font-bold text-ink-900 shadow-sm lg:hidden"
          >
            <SlidersHorizontal className="h-4 w-4" aria-hidden /> Filters
          </button>
        </div>
      </div>

      <div className="mt-7 grid items-start gap-6 lg:grid-cols-[300px_1fr]">
        <aside className={cx('lg:sticky lg:top-24', !mobileFiltersOpen && 'max-lg:hidden')}>
          <FilterPanel values={filters} onApply={applyFilters} onReset={resetFilters} />
        </aside>

        <section aria-label="Event results">
          {!loading && !error && (
            <p role="status" className="mb-4 text-sm font-medium text-ink-500">
              {visibleEvents.length} upcoming event{visibleEvents.length === 1 ? '' : 's'}
              {filters.category && (
                <>
                  {' '}in <span className="font-bold text-ink-900">{filters.category}</span>
                </>
              )}
            </p>
          )}

          {loading ? (
            <SkeletonGrid count={6} />
          ) : error ? (
            <ErrorState title="We couldn't load events" message={error.message} onRetry={retry} />
          ) : visibleEvents.length === 0 ? (
            <EmptyState
              title="No events match those filters"
              message="Try a wider date range, a different category, or clear your filters to see everything upcoming."
              actionLabel="Clear all filters"
              onAction={resetFilters}
            />
          ) : (
            <div className="grid gap-5 sm:grid-cols-2 2xl:grid-cols-3">
              {visibleEvents.map((event) => (
                <EventCard key={event.id} event={event} />
              ))}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
