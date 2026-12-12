import { useCallback, useEffect, useState } from 'react';
import { Search } from 'lucide-react';
import DataTable from '../../components/DataTable';
import Pagination from '../../components/Pagination';
import { StatusBadge } from '../../components/Badges';
import { EmptyState, ErrorState, TableSkeleton } from '../../components/States';
import { api } from '../../lib/api';
import { formatDateTime, formatPaise } from '../../lib/format';

const PAGE_SIZE = 10;

export default function AdminBookings() {
  const [bookings, setBookings] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);

  const [searchInput, setSearchInput] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);

  useEffect(() => {
    const t = window.setTimeout(() => {
      setDebouncedSearch(searchInput.trim());
      setPage(1);
    }, 300);
    return () => window.clearTimeout(t);
  }, [searchInput]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.bookings.adminList({
        search: debouncedSearch || undefined,
        status: status || undefined,
        limit: PAGE_SIZE,
        offset: (page - 1) * PAGE_SIZE,
      });
      setBookings(data?.items || []);
      setTotal(data?.total ?? 0);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, [debouncedSearch, status, page]);

  useEffect(() => {
    load();
  }, [load, reloadKey]);

  return (
    <div>
      <h2 className="text-2xl font-extrabold tracking-tight text-ink-900">Manage Bookings</h2>
      <p className="mt-1 text-sm text-ink-500">Every booking across all users, newest first.</p>

      <div className="mt-5 flex flex-col gap-2.5 sm:flex-row sm:items-center">
        <div className="relative flex-1 sm:max-w-md">
          <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4.5 w-4.5 -translate-y-1/2 text-ink-400" aria-hidden />
          <label htmlFor="admin-bookings-search" className="sr-only">Search bookings by user email or event</label>
          <input
            id="admin-bookings-search"
            type="search"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="Search by user email or event…"
            className="h-11 w-full rounded-xl border border-ink-900/15 bg-white pl-10 pr-3.5 text-[15px] text-ink-900 placeholder:text-ink-400 shadow-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/25"
          />
        </div>
        <div>
          <label htmlFor="admin-bookings-status" className="sr-only">Filter by status</label>
          <select
            id="admin-bookings-status"
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
            className="h-11 rounded-xl border border-ink-900/15 bg-white px-3 text-sm font-semibold text-ink-900 shadow-sm focus:border-brand-500 focus:outline-none"
          >
            <option value="">All statuses</option>
            <option value="confirmed">Confirmed</option>
            <option value="cancelled">Cancelled</option>
          </select>
        </div>
      </div>

      <section aria-label="All bookings" className="mt-5">
        {loading ? (
          <TableSkeleton rows={6} cols={7} />
        ) : error ? (
          <ErrorState title="We couldn't load bookings" message={error.message} onRetry={() => setReloadKey((k) => k + 1)} />
        ) : bookings.length === 0 ? (
          <EmptyState
            title="No bookings found"
            message="Try a different search or status filter."
            actionLabel={searchInput || status ? 'Clear search & filters' : undefined}
            onAction={
              searchInput || status
                ? () => {
                    setSearchInput('');
                    setStatus('');
                    setPage(1);
                  }
                : undefined
            }
          />
        ) : (
          <>
            <DataTable
              caption="All bookings"
              rows={bookings}
              columns={[
                { key: 'id', label: 'Booking', render: (b) => <span className="font-bold text-ink-900">#{String(b.id).padStart(4, '0')}</span> },
                { key: 'email', label: 'User Email', render: (b) => b.user_email },
                { key: 'event', label: 'Event', render: (b) => <span className="font-semibold text-ink-900">{b.event_name}</span> },
                { key: 'tickets', label: 'Tickets', render: (b) => b.tickets },
                { key: 'total', label: 'Total', render: (b) => formatPaise(b.total_price) },
                { key: 'date', label: 'Booking Date', render: (b) => formatDateTime(b.booked_at) },
                { key: 'status', label: 'Status', render: (b) => <StatusBadge status={b.status} /> },
              ]}
            />
            <div className="mt-5 flex justify-center sm:justify-end">
              <Pagination page={page} pageSize={PAGE_SIZE} total={total} onPageChange={setPage} />
            </div>
          </>
        )}
      </section>
    </div>
  );
}
