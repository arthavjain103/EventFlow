import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  CalendarDays,
  Clock3,
  Hash,
  MapPin,
  ShieldCheck,
  Ticket,
  Users,
} from 'lucide-react';
import Button from '../components/Button';
import { Modal } from '../components/Modal';
import TicketQuantitySelector from '../components/TicketQuantitySelector';
import { CategoryChip, StatusBadge } from '../components/Badges';
import { ErrorState } from '../components/States';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { eventBlurb, eventImage, imageFallback } from '../data/categories';
import { api } from '../lib/api';
import { formatDateTime, formatPaise, isPast, seatsLabel } from '../lib/format';
import { cx } from '../lib/format';

function DetailSkeleton() {
  return (
    <div role="status" aria-label="Loading event" className="mx-auto w-full max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="h-5 w-32 animate-pulse rounded bg-cream-200" />
      <div className="mt-5 aspect-[21/9] animate-pulse rounded-[2rem] bg-cream-200 max-sm:aspect-[16/9]" />
      <div className="mt-8 grid gap-6 lg:grid-cols-[1fr_360px]">
        <div className="space-y-3">
          <div className="h-9 w-2/3 animate-pulse rounded bg-cream-200" />
          <div className="h-4 w-full animate-pulse rounded bg-cream-200" />
          <div className="h-4 w-5/6 animate-pulse rounded bg-cream-200" />
          <div className="h-4 w-4/6 animate-pulse rounded bg-cream-200" />
        </div>
        <div className="h-72 animate-pulse rounded-3xl bg-cream-200" />
      </div>
    </div>
  );
}

export default function EventDetails() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const toast = useToast();

  const [event, setEvent] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [quantity, setQuantity] = useState(1);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [booking, setBooking] = useState(false);
  const [bookingError, setBookingError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.events.get(id);
      setEvent(data);
      setQuantity((q) => Math.min(Math.max(1, q), Math.max(1, data.seats_available || 1)));
    } catch (err) {
      setError(err);
      setEvent(null);
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load, reloadKey]);

  if (loading) return <DetailSkeleton />;

  if (error || !event) {
    return (
      <main className="mx-auto w-full max-w-3xl px-4 py-12 sm:px-6">
        <ErrorState
          title={error?.status === 404 ? 'Event not found' : 'We couldn\u2019t load this event'}
          message={
            error?.status === 404
              ? 'This event may have been removed or never existed.'
              : error?.message || 'Please try again in a moment.'
          }
          onRetry={() => setReloadKey((k) => k + 1)}
        />
        <div className="mt-6 text-center">
          <Link to="/events" className="inline-flex items-center gap-1.5 text-sm font-bold text-brand-600 hover:text-brand-700">
            <ArrowLeft className="h-4 w-4" aria-hidden /> Back to all events
          </Link>
        </div>
      </main>
    );
  }

  const soldOut = event.seats_available <= 0;
  const started = isPast(event.starts_at);
  const unavailable = soldOut || started;
  const safeQuantity = Math.min(quantity, Math.max(0, event.seats_available));
  const total = event.ticket_price * safeQuantity;
  const lowSeats = !soldOut && !started && event.seats_available <= 10;

  const openBooking = () => {
    if (!user) {
      toast.info('Log in to book tickets — it only takes a moment.');
      navigate('/login', { state: { from: { pathname: `/events/${event.id}` } } });
      return;
    }
    setBookingError('');
    setConfirmOpen(true);
  };

  const confirmBooking = async () => {
    setBooking(true);
    setBookingError('');
    try {
      const created = await api.events.book(event.id, safeQuantity);
      setConfirmOpen(false);
      toast.success(
        `Booked! ${created.tickets} ticket${created.tickets > 1 ? 's' : ''} for ${event.name} — booking #${String(created.id).padStart(4, '0')}.`,
      );
      navigate('/my-bookings');
    } catch (err) {
      if (err.status === 409 || err.code === 'EVENT_STARTED' || err.code === 'EVENT_NOT_FOUND') {
        // Availability changed under us — refresh from the backend truth.
        setConfirmOpen(false);
        toast.error(err.message);
        load();
      } else {
        setBookingError(err.message);
      }
    } finally {
      setBooking(false);
    }
  };

  const meta = [
    { Icon: CalendarDays, label: 'Date & time', value: formatDateTime(event.starts_at) },
    { Icon: MapPin, label: 'Venue', value: event.venue },
    { Icon: Hash, label: 'Event code', value: event.event_code },
    { Icon: Users, label: 'Availability', value: started ? 'Event has started' : seatsLabel(event.seats_available) },
  ];

  return (
    <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
      <Link to="/events" className="inline-flex items-center gap-1.5 text-sm font-bold text-ink-700 transition hover:text-brand-600">
        <ArrowLeft className="h-4 w-4" aria-hidden /> All events
      </Link>

      <div className="relative mt-4 overflow-hidden rounded-[2rem] shadow-card">
        <img
          src={eventImage(event)}
          alt=""
          onError={(e) => {
            e.currentTarget.src = imageFallback(event.id);
          }}
          className="aspect-[16/8] w-full object-cover max-sm:aspect-[16/10] sm:max-h-[440px]"
        />
        <span className="absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-ink-950/55 to-transparent" aria-hidden />
        <CategoryChip className="absolute left-4 top-4 sm:left-5 sm:top-5">{event.category}</CategoryChip>
        <div className="absolute right-4 top-4 flex gap-2 sm:right-5 sm:top-5">
          {soldOut && <StatusBadge status="soldout" />}
          {started && <StatusBadge status="started" />}
        </div>
        <h1 className="absolute bottom-4 left-4 right-4 text-3xl font-extrabold leading-tight text-white drop-shadow sm:bottom-6 sm:left-6 sm:text-4xl">
          {event.name}
        </h1>
      </div>

      <div className="mt-8 grid items-start gap-6 lg:grid-cols-[1fr_370px]">
        <div className="min-w-0">
          <section aria-label="Event details" className="rounded-3xl border border-ink-900/5 bg-white p-6 shadow-card sm:p-7">
            <h2 className="text-xl font-extrabold text-ink-900">About this event</h2>
            <p className="mt-3 text-[15px] leading-relaxed text-ink-700">{eventBlurb(event)}</p>
            <dl className="mt-6 grid gap-4 border-t border-ink-900/10 pt-6 sm:grid-cols-2">
              {meta.map(({ Icon, label, value }) => (
                <div key={label} className="flex gap-3">
                  <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
                    <Icon className="h-5 w-5" aria-hidden />
                  </span>
                  <div className="min-w-0">
                    <dt className="text-xs font-bold uppercase tracking-wider text-ink-400">{label}</dt>
                    <dd className="mt-0.5 truncate text-[15px] font-semibold text-ink-900" title={value}>{value}</dd>
                  </div>
                </div>
              ))}
            </dl>
          </section>

          <section className="mt-5 flex gap-3.5 rounded-3xl border border-ink-900/5 bg-white p-5 shadow-card sm:p-6" aria-label="Booking guarantee">
            <ShieldCheck className="h-6 w-6 shrink-0 text-emerald-600" aria-hidden />
            <div>
              <h3 className="font-bold text-ink-900">Zero-oversell booking</h3>
              <p className="mt-1 text-sm leading-relaxed text-ink-500">
                Seats are reserved with a single atomic database operation. If they sell out
                while you browse, booking will politely say so — you’ll never pay for a seat
                that isn’t yours. Cancellations before the event starts release seats instantly.
              </p>
            </div>
          </section>
        </div>

        <aside className="rounded-3xl border border-ink-900/5 bg-white p-6 shadow-card lg:sticky lg:top-24" aria-label="Book tickets">
          <p className="text-sm font-medium text-ink-500">
            {formatPaise(event.ticket_price)} <span className="text-ink-400">per ticket</span>
          </p>
          <p className={cx('mt-1.5 text-sm font-bold', lowSeats ? 'text-brand-600' : 'text-ink-700')}>
            {started ? 'Booking closed — event has started' : seatsLabel(event.seats_available)}
          </p>

          {started && (
            <div role="alert" className="mt-4 flex gap-2.5 rounded-2xl bg-amber-50 px-4 py-3 text-sm font-medium text-amber-900">
              <Clock3 className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
              This event has already started, so tickets can no longer be booked.
            </div>
          )}
          {soldOut && !started && (
            <div role="alert" className="mt-4 rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-800">
              This event is sold out. Join the waitlist buzz by exploring similar events.
            </div>
          )}

          <div className="mt-5">
            <TicketQuantitySelector
              value={safeQuantity}
              max={Math.max(0, event.seats_available)}
              onChange={setQuantity}
              disabled={unavailable}
            />
          </div>

          <dl className="mt-5 space-y-2 border-t border-dashed border-ink-900/15 pt-4 text-sm">
            <div className="flex justify-between text-ink-500">
              <dt>
                {formatPaise(event.ticket_price)} × {safeQuantity} ticket{safeQuantity === 1 ? '' : 's'}
              </dt>
              <dd className="font-semibold text-ink-700">{formatPaise(total)}</dd>
            </div>
            <div className="flex justify-between text-base font-extrabold text-ink-900">
              <dt>Total</dt>
              <dd>{formatPaise(total)}</dd>
            </div>
          </dl>

          <Button
            size="lg"
            className="mt-5 w-full"
            disabled={unavailable || safeQuantity < 1}
            onClick={openBooking}
          >
            <Ticket className="h-4.5 w-4.5" aria-hidden />
            {soldOut ? 'Sold Out' : started ? 'Booking Closed' : 'Book Tickets'}
          </Button>
          <p className="mt-3 text-center text-xs leading-relaxed text-ink-400">
            The backend confirms availability when you book — this page never books on stale seat counts.
          </p>
          {soldOut && (
            <Link to={`/events?category=${encodeURIComponent(event.category)}`} className="mt-2 block text-center text-sm font-bold text-brand-600 hover:underline">
              Browse more {event.category} events
            </Link>
          )}
        </aside>
      </div>

      <Modal open={confirmOpen} onClose={() => !booking && setConfirmOpen(false)} title="Confirm your booking">
        <div className="flex gap-4">
          <img
            src={eventImage(event)}
            alt=""
            onError={(e) => {
              e.currentTarget.src = imageFallback(event.id);
            }}
            className="h-20 w-28 shrink-0 rounded-2xl object-cover max-sm:hidden"
          />
          <div className="min-w-0">
            <p className="font-extrabold text-ink-900">{event.name}</p>
            <p className="mt-1 text-sm text-ink-500">{formatDateTime(event.starts_at)}</p>
            <p className="text-sm text-ink-500">{event.venue}</p>
          </div>
        </div>

        {bookingError && (
          <div role="alert" className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800">
            {bookingError}
          </div>
        )}

        <dl className="mt-5 space-y-2 rounded-2xl bg-cream-100 px-4 py-3.5 text-sm">
          <div className="flex justify-between">
            <dt className="text-ink-500">Tickets</dt>
            <dd className="font-bold text-ink-900">{safeQuantity}</dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-ink-500">Price per ticket</dt>
            <dd className="font-semibold text-ink-700">{formatPaise(event.ticket_price)}</dd>
          </div>
          <div className="flex justify-between border-t border-dashed border-ink-900/15 pt-2 text-base font-extrabold text-ink-900">
            <dt>Total to pay</dt>
            <dd>{formatPaise(total)}</dd>
          </div>
        </dl>

        <div className="mt-6 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="outline" onClick={() => setConfirmOpen(false)} disabled={booking}>
            Keep browsing
          </Button>
          <Button onClick={confirmBooking} loading={booking}>
            <Ticket className="h-4 w-4" aria-hidden /> Confirm booking
          </Button>
        </div>
      </Modal>
    </main>
  );
}
