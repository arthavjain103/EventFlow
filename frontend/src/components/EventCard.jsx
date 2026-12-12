import { Link } from 'react-router-dom';
import { ArrowRight, CalendarDays, MapPin, Users } from 'lucide-react';
import { eventImage, imageFallback } from '../data/categories';
import { formatDateTime, formatPaise, isPast, seatsLabel } from '../lib/format';
import { CategoryChip, StatusBadge } from './Badges';
import { cx } from '../lib/format';

export default function EventCard({ event }) {
  const soldOut = event.seats_available <= 0;
  const started = isPast(event.starts_at);
  const lowSeats = !soldOut && !started && event.seats_available <= 10;

  return (
    <article className="group flex flex-col overflow-hidden rounded-2xl border border-ink-900/10 bg-white shadow-card transition duration-300 hover:-translate-y-0.5 hover:border-ink-900/20 hover:shadow-lift">
      <Link to={`/events/${event.id}`} className="relative block aspect-[16/9] overflow-hidden" aria-label={`View ${event.name}`}>
        <img
          src={eventImage(event)}
          alt=""
          loading="lazy"
          onError={(e) => {
            e.currentTarget.src = imageFallback(event.id || event.event_code);
          }}
          className={cx('h-full w-full object-cover transition duration-500 group-hover:scale-105', soldOut && 'opacity-70 saturate-50')}
        />
        <span className="absolute inset-x-0 bottom-0 h-16 bg-gradient-to-t from-ink-950/45 to-transparent" aria-hidden />
        <CategoryChip className="absolute left-3 top-3">{event.category}</CategoryChip>
        {soldOut ? (
          <span className="absolute right-3 top-3"><StatusBadge status="soldout" /></span>
        ) : started ? (
          <span className="absolute right-3 top-3"><StatusBadge status="started" /></span>
        ) : null}
      </Link>

      <div className="flex flex-1 flex-col p-5">
        <h3 className="text-lg font-extrabold leading-snug text-ink-900">
          <Link to={`/events/${event.id}`} className="transition hover:text-brand-600">
            {event.name}
          </Link>
        </h3>
        <ul className="mt-2.5 space-y-1.5 text-sm text-ink-500">
          <li className="flex items-center gap-2">
            <CalendarDays className="h-4 w-4 shrink-0 text-brand-500" aria-hidden />
            {formatDateTime(event.starts_at)}
          </li>
          <li className="flex items-center gap-2">
            <MapPin className="h-4 w-4 shrink-0 text-brand-500" aria-hidden />
            <span className="truncate">{event.venue}</span>
          </li>
          <li className={cx('flex items-center gap-2 font-medium', lowSeats && 'text-brand-600')}>
            <Users className="h-4 w-4 shrink-0" aria-hidden />
            {started ? 'Event has started' : seatsLabel(event.seats_available)}
          </li>
        </ul>
        <div className="mt-auto flex items-end justify-between gap-3 pt-4">
          <p className="text-sm text-ink-500">
            From{' '}
            <span className="text-lg font-extrabold text-ink-900">{formatPaise(event.ticket_price)}</span>
          </p>
          {soldOut || started ? (
            <Link
              to={`/events/${event.id}`}
              className="inline-flex h-10 items-center gap-1.5 rounded-xl border border-ink-900/15 bg-white px-4 text-sm font-bold text-ink-700 transition hover:border-ink-900/30"
            >
              Details <ArrowRight className="h-4 w-4" aria-hidden />
            </Link>
          ) : (
            <Link
              to={`/events/${event.id}`}
              className="inline-flex h-10 items-center gap-1.5 rounded-lg bg-ink-900 px-4 text-sm font-bold text-white shadow-sm transition hover:bg-brand-600 active:scale-[0.98]"
            >
              Book Now <ArrowRight className="h-4 w-4" aria-hidden />
            </Link>
          )}
        </div>
      </div>
    </article>
  );
}
