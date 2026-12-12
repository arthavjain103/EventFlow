import { Link } from 'react-router-dom';
import { CalendarDays, MapPin, Ticket, XCircle } from 'lucide-react';
import { eventImage, imageFallback } from '../data/categories';
import { formatDateTime, formatPaise, isPast } from '../lib/format';
import { StatusBadge } from './Badges';
import Button from './Button';

/**
 * Booking row card for My Bookings. `event` is enriched client-side
 * (booking payloads carry only ids); it may be undefined while loading
 * or null when the event was deleted.
 */
export default function BookingCard({ booking, event, onCancel, cancelling = false }) {
  const eventStarted = event ? isPast(event.starts_at) : false;
  const canCancel = booking.status === 'confirmed' && event && !eventStarted;

  return (
    <article className="flex flex-col gap-4 rounded-2xl border border-ink-900/10 bg-white p-4 shadow-card sm:flex-row sm:items-center sm:p-5">
      <Link to={event ? `/events/${event.id}` : '#'} className="relative block shrink-0 overflow-hidden rounded-2xl max-sm:aspect-[16/7] sm:h-24 sm:w-36" aria-label={event ? `View ${event.name}` : undefined} tabIndex={event ? 0 : -1}>
        <img
          src={event ? eventImage(event) : imageFallback(booking.id)}
          alt=""
          loading="lazy"
          onError={(e) => {
            e.currentTarget.src = imageFallback(booking.id);
          }}
          className="h-full w-full object-cover"
        />
      </Link>

      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="text-base font-extrabold text-ink-900">
            {event ? (
              <Link to={`/events/${event.id}`} className="hover:text-brand-600">{event.name}</Link>
            ) : (
              'Event unavailable'
            )}
          </h3>
          <StatusBadge status={booking.status} />
          {booking.status === 'confirmed' && eventStarted && <StatusBadge status="started" />}
        </div>
        <ul className="mt-1.5 space-y-1 text-sm text-ink-500">
          <li className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <span className="font-semibold text-ink-700">Booking #{String(booking.id).padStart(4, '0')}</span>
            <span className="inline-flex items-center gap-1.5">
              <Ticket className="h-3.5 w-3.5 text-brand-500" aria-hidden /> {booking.tickets} ticket{booking.tickets > 1 ? 's' : ''}
            </span>
            <span className="font-bold text-ink-900">{formatPaise(booking.total_price)}</span>
          </li>
          {event && (
            <>
              <li className="flex items-center gap-1.5">
                <CalendarDays className="h-3.5 w-3.5 text-brand-500" aria-hidden /> {formatDateTime(event.starts_at)}
              </li>
              <li className="flex items-center gap-1.5">
                <MapPin className="h-3.5 w-3.5 text-brand-500" aria-hidden /> {event.venue}
              </li>
            </>
          )}
          <li className="text-xs text-ink-400">Booked {formatDateTime(booking.booked_at)}</li>
        </ul>
      </div>

      <div className="flex shrink-0 gap-2 max-sm:w-full">
        {event && (
          <Link to={`/events/${event.id}`} className="max-sm:flex-1">
            <Button variant="outline" className="w-full max-sm:w-full">View Event</Button>
          </Link>
        )}
        {canCancel && (
          <Button variant="dangerOutline" loading={cancelling} onClick={() => onCancel?.(booking)} className="max-sm:flex-1">
            <XCircle className="h-4 w-4" aria-hidden /> Cancel
          </Button>
        )}
      </div>
    </article>
  );
}
