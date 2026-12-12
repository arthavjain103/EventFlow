import { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { TicketX } from 'lucide-react';
import BookingCard from '../components/BookingCard';
import { ConfirmationDialog } from '../components/Modal';
import { EmptyState, ErrorState } from '../components/States';
import { useToast } from '../context/ToastContext';
import { api } from '../lib/api';
import { cx } from '../lib/format';

const TABS = [
  { key: 'all', label: 'All' },
  { key: 'confirmed', label: 'Confirmed' },
  { key: 'cancelled', label: 'Cancelled' },
];

function BookingSkeleton() {
  return (
    <div aria-hidden className="flex gap-4 rounded-3xl border border-ink-900/5 bg-white p-5 shadow-card">
      <div className="h-24 w-36 shrink-0 animate-pulse rounded-2xl bg-cream-200 max-sm:hidden" />
      <div className="flex-1 space-y-2.5">
        <div className="h-5 w-1/2 animate-pulse rounded bg-cream-200" />
        <div className="h-4 w-2/3 animate-pulse rounded bg-cream-200" />
        <div className="h-4 w-1/3 animate-pulse rounded bg-cream-200" />
      </div>
    </div>
  );
}

export default function MyBookings() {
  const toast = useToast();
  const navigate = useNavigate();
  const [bookings, setBookings] = useState([]);
  const [eventsById, setEventsById] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [tab, setTab] = useState('all');
  const [cancellingBooking, setCancellingBooking] = useState(null);
  const [cancelling, setCancelling] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const mine = await api.bookings.mine();
      const list = Array.isArray(mine) ? mine : [];
      setBookings(list);

      // Booking payloads carry only event_id — enrich with event details.
      const uniqueIds = [...new Set(list.map((b) => b.event_id))];
      const entries = await Promise.all(
        uniqueIds.map(async (eventId) => {
          try {
            const event = await api.events.get(eventId);
            return [eventId, event];
          } catch {
            return [eventId, null];
          }
        }),
      );
      setEventsById(Object.fromEntries(entries));
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load, reloadKey]);

  const counts = useMemo(
    () => ({
      all: bookings.length,
      confirmed: bookings.filter((b) => b.status === 'confirmed').length,
      cancelled: bookings.filter((b) => b.status === 'cancelled').length,
    }),
    [bookings],
  );

  const visible = useMemo(
    () => (tab === 'all' ? bookings : bookings.filter((b) => b.status === tab)),
    [bookings, tab],
  );

  const confirmCancel = async () => {
    if (!cancellingBooking) return;
    setCancelling(true);
    try {
      await api.bookings.cancel(cancellingBooking.id);
      toast.success('Booking cancelled — your seats have been released.');
      setCancellingBooking(null);
      load();
    } catch (err) {
      toast.error(err.message || 'Could not cancel this booking.');
      setCancellingBooking(null);
      load();
    } finally {
      setCancelling(false);
    }
  };

  const cancelEventName = cancellingBooking
    ? eventsById[cancellingBooking.event_id]?.name || 'this event'
    : 'this event';

  return (
    <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8 sm:px-6 lg:px-8 lg:py-10">
      <h1 className="text-3xl font-extrabold tracking-tight text-ink-900 sm:text-4xl">My Bookings</h1>
      <p className="mt-1.5 text-ink-500">
        {counts.all > 0
          ? `${counts.confirmed} confirmed · ${counts.cancelled} cancelled. Cancel confirmed bookings before their event starts.`
          : 'Every ticket you book will show up here.'}
      </p>

      <div role="tablist" aria-label="Filter bookings by status" className="mt-6 flex gap-1.5 overflow-x-auto no-scrollbar">
        {TABS.map(({ key, label }) => {
          const active = tab === key;
          return (
            <button
              key={key}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setTab(key)}
              className={cx(
                'flex shrink-0 items-center gap-2 rounded-full px-4 py-2.5 text-sm font-bold transition',
                active ? 'bg-ink-900 text-white shadow-sm' : 'border border-ink-900/15 bg-white text-ink-700 hover:border-ink-900/30',
              )}
            >
              {label}
              <span className={cx('rounded-full px-2 py-0.5 text-xs font-extrabold', active ? 'bg-white/20 text-white' : 'bg-cream-200 text-ink-700')}>
                {counts[key]}
              </span>
            </button>
          );
        })}
      </div>

      <section aria-label="Your bookings" className="mt-6">
        {loading ? (
          <div role="status" aria-label="Loading bookings" className="space-y-4">
            {[0, 1, 2].map((i) => (
              <BookingSkeleton key={i} />
            ))}
          </div>
        ) : error ? (
          <ErrorState
            title="We couldn't load your bookings"
            message={error.message}
            onRetry={() => setReloadKey((k) => k + 1)}
          />
        ) : bookings.length === 0 ? (
          <EmptyState
            icon={TicketX}
            title="No bookings yet"
            message="When you book an event, your tickets will appear here with dates, prices and cancellation options."
            actionLabel="Explore events"
            onAction={() => navigate('/events')}
          />
        ) : visible.length === 0 ? (
          <EmptyState
            title={`No ${tab} bookings`}
            message={
              tab === 'cancelled'
                ? 'Cancelled bookings will be kept here for your records.'
                : 'You have no confirmed bookings right now — find your next event.'
            }
            actionLabel={tab === 'confirmed' ? 'Explore events' : undefined}
            onAction={tab === 'confirmed' ? () => navigate('/events') : undefined}
          />
        ) : (
          <div className="space-y-4">
            {visible.map((booking) => (
              <BookingCard
                key={booking.id}
                booking={booking}
                event={eventsById[booking.event_id]}
                onCancel={setCancellingBooking}
              />
            ))}
          </div>
        )}
      </section>

      <ConfirmationDialog
        open={Boolean(cancellingBooking)}
        onClose={() => !cancelling && setCancellingBooking(null)}
        onConfirm={confirmCancel}
        title="Cancel this booking?"
        message={`You are about to cancel ${cancellingBooking?.tickets || ''} ticket(s) for ${cancelEventName}. The seats will be released for other fans immediately. This cannot be undone — you can book again if seats remain.`}
        confirmLabel="Yes, cancel booking"
        cancelLabel="Keep my booking"
        danger
        loading={cancelling}
      />
    </main>
  );
}
