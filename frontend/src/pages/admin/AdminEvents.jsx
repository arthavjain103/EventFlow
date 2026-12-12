import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { CalendarPlus, Pencil, Plus, Search, Trash2 } from 'lucide-react';
import Button from '../../components/Button';
import DataTable, { IconActionButton, RowActions } from '../../components/DataTable';
import { FormInput } from '../../components/Forms';
import { Modal, ConfirmationDialog } from '../../components/Modal';
import { EmptyState, ErrorState, TableSkeleton } from '../../components/States';
import { useToast } from '../../context/ToastContext';
import { api } from '../../lib/api';
import { formatDateTime, formatPaise } from '../../lib/format';

export default function AdminEvents() {
  const toast = useToast();
  const navigate = useNavigate();
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [query, setQuery] = useState('');

  const [deleting, setDeleting] = useState(null);
  const [deleteBusy, setDeleteBusy] = useState(false);
  const [seatsEvent, setSeatsEvent] = useState(null);
  const [additionalSeats, setAdditionalSeats] = useState('');
  const [seatsError, setSeatsError] = useState('');
  const [seatsBusy, setSeatsBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.events.list({ limit: 100, offset: 0 });
      setEvents(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load, reloadKey]);

  const visible = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return events;
    return events.filter((e) =>
      [e.name, e.event_code, e.venue, e.category].some((v) => String(v).toLowerCase().includes(q)),
    );
  }, [events, query]);

  const confirmDelete = async () => {
    if (!deleting) return;
    setDeleteBusy(true);
    try {
      await api.events.remove(deleting.id);
      toast.success(`Deleted “${deleting.name}”. Existing bookings stay on record for audit.`);
      setDeleting(null);
      load();
    } catch (err) {
      toast.error(err.message);
      setDeleting(null);
    } finally {
      setDeleteBusy(false);
    }
  };

  const openSeatsModal = (event) => {
    setSeatsEvent(event);
    setAdditionalSeats('');
    setSeatsError('');
  };

  const confirmAddSeats = async () => {
    const n = Number(additionalSeats);
    if (!Number.isInteger(n) || n <= 0) {
      setSeatsError('Enter a whole number greater than 0.');
      return;
    }
    setSeatsBusy(true);
    setSeatsError('');
    try {
      const updated = await api.events.addSeats(seatsEvent.id, n);
      toast.success(`Added ${n} seats to “${updated.name}” — now ${updated.seats_available} available.`);
      setSeatsEvent(null);
      load();
    } catch (err) {
      setSeatsError(err.message);
    } finally {
      setSeatsBusy(false);
    }
  };

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-extrabold tracking-tight text-ink-900">Manage Events</h2>
          <p className="mt-1 text-sm text-ink-500">Upcoming events. Deleting soft-deletes — bookings remain auditable.</p>
        </div>
        <Link to="/admin/events/new">
          <Button>
            <CalendarPlus className="h-4 w-4" aria-hidden /> Add Event
          </Button>
        </Link>
      </div>

      <div className="relative mt-5 max-w-md">
        <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4.5 w-4.5 -translate-y-1/2 text-ink-400" aria-hidden />
        <label htmlFor="admin-events-search" className="sr-only">Search events</label>
        <input
          id="admin-events-search"
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search by name, code, venue or category…"
          className="h-11 w-full rounded-xl border border-ink-900/15 bg-white pl-10 pr-3.5 text-[15px] text-ink-900 placeholder:text-ink-400 shadow-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/25"
        />
      </div>

      <section aria-label="Events table" className="mt-5">
        {loading ? (
          <TableSkeleton rows={6} cols={8} />
        ) : error ? (
          <ErrorState title="We couldn't load events" message={error.message} onRetry={() => setReloadKey((k) => k + 1)} />
        ) : visible.length === 0 ? (
          <EmptyState
            title={events.length === 0 ? 'No events yet' : 'No events match your search'}
            message={
              events.length === 0
                ? 'Create your first event and it will appear here and on the customer site.'
                : 'Try a different search term.'
            }
            actionLabel={events.length === 0 ? 'Add your first event' : undefined}
            onAction={events.length === 0 ? () => navigate('/admin/events/new') : undefined}
          />
        ) : (
          <DataTable
            caption="All upcoming events"
            rows={visible}
            columns={[
              { key: 'code', label: 'Event Code', render: (e) => <span className="font-bold text-ink-900">{e.event_code}</span> },
              { key: 'name', label: 'Name', render: (e) => <span className="font-semibold text-ink-900">{e.name}</span> },
              { key: 'category', label: 'Category', render: (e) => e.category },
              { key: 'venue', label: 'Venue', render: (e) => e.venue },
              { key: 'starts', label: 'Start', render: (e) => formatDateTime(e.starts_at) },
              { key: 'price', label: 'Price', render: (e) => formatPaise(e.ticket_price) },
              { key: 'seats', label: 'Seats', render: (e) => e.seats_available },
              {
                key: 'actions',
                label: 'Actions',
                align: 'right',
                render: (e) => (
                  <RowActions>
                    <button
                      type="button"
                      onClick={() => openSeatsModal(e)}
                      className="flex h-9 items-center gap-1 rounded-lg px-2.5 text-sm font-semibold text-brand-600 transition hover:bg-brand-50"
                    >
                      <Plus className="h-4 w-4" aria-hidden /> Seats
                    </button>
                    <Link to={`/admin/events/${e.id}/edit`} aria-label={`Edit ${e.name}`} title="Edit event" className="flex h-9 min-w-9 items-center justify-center rounded-lg px-2 text-ink-700 transition hover:bg-cream-200 hover:text-ink-900">
                      <Pencil className="h-4 w-4" aria-hidden />
                    </Link>
                    <IconActionButton label={`Delete ${e.name}`} danger onClick={() => setDeleting(e)}>
                      <Trash2 className="h-4 w-4" aria-hidden />
                    </IconActionButton>
                  </RowActions>
                ),
              },
            ]}
          />
        )}
      </section>

      <Modal open={Boolean(seatsEvent)} onClose={() => !seatsBusy && setSeatsEvent(null)} title="Add seats">
        {seatsEvent && (
          <div>
            <p className="text-sm text-ink-500">
              Event: <span className="font-bold text-ink-900">{seatsEvent.name}</span>
            </p>
            <p className="mt-1 text-sm text-ink-500">
              Currently available:{' '}
              <span className="font-bold text-ink-900">{seatsEvent.seats_available} seats</span>
            </p>
            <div className="mt-4">
              <FormInput
                label="Additional seats"
                type="number"
                min="1"
                step="1"
                inputMode="numeric"
                placeholder="e.g. 25"
                value={additionalSeats}
                onChange={(e) => setAdditionalSeats(e.target.value)}
                error={seatsError}
                autoFocus
              />
            </div>
            <div className="mt-6 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
              <Button variant="outline" onClick={() => setSeatsEvent(null)} disabled={seatsBusy}>
                Cancel
              </Button>
              <Button onClick={confirmAddSeats} loading={seatsBusy}>
                <Plus className="h-4 w-4" aria-hidden /> Add seats
              </Button>
            </div>
          </div>
        )}
      </Modal>

      <ConfirmationDialog
        open={Boolean(deleting)}
        onClose={() => !deleteBusy && setDeleting(null)}
        onConfirm={confirmDelete}
        title="Delete this event?"
        message={`“${deleting?.name || 'This event'}” will be removed from listings and can no longer be booked. Existing bookings remain on record. This cannot be undone from here.`}
        confirmLabel="Delete event"
        danger
        loading={deleteBusy}
      />
    </div>
  );
}
