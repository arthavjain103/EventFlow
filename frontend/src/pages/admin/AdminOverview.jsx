import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, CalendarDays, MousePointerClick, Ticket, Users } from 'lucide-react';
import DataTable from '../../components/DataTable';
import { StatusBadge } from '../../components/Badges';
import { ErrorState, TableSkeleton } from '../../components/States';
import { CATEGORIES } from '../../data/categories';
import { api } from '../../lib/api';
import { formatDateTime, formatPaise } from '../../lib/format';

function StatCard({ Icon, label, value, hint }) {
  return (
    <div className="rounded-3xl border border-ink-900/5 bg-white p-5 shadow-card">
      <div className="flex items-center justify-between">
        <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
          <Icon className="h-5.5 w-5.5" aria-hidden />
        </span>
      </div>
      <p className="mt-3 text-3xl font-extrabold tracking-tight text-ink-900">{value}</p>
      <p className="mt-0.5 text-sm font-semibold text-ink-700">{label}</p>
      {hint && <p className="mt-1 text-[13px] text-ink-400">{hint}</p>}
    </div>
  );
}

function BarRow({ label, value, max, suffix = '' }) {
  const pct = max > 0 ? Math.round((value / max) * 100) : 0;
  return (
    <div>
      <div className="mb-1 flex items-baseline justify-between gap-3 text-sm">
        <span className="font-semibold text-ink-700">{label}</span>
        <span className="font-bold text-ink-900">
          {value.toLocaleString('en-IN')}
          {suffix}
        </span>
      </div>
      <div className="h-2.5 overflow-hidden rounded-full bg-cream-200" role="img" aria-label={`${label}: ${value}`}>
        <div className="h-full rounded-full bg-brand-500 transition-all duration-500" style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

export default function AdminOverview() {
  const [events, setEvents] = useState([]);
  const [recentBookings, setRecentBookings] = useState([]);
  const [totalBookings, setTotalBookings] = useState(0);
  const [allBookingsForChart, setAllBookingsForChart] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [eventList, recentPage, chartPage] = await Promise.all([
        api.events.list({ limit: 100, offset: 0 }),
        api.bookings.adminList({ limit: 5, offset: 0 }),
        api.bookings.adminList({ limit: 100, offset: 0 }),
      ]);
      setEvents(Array.isArray(eventList) ? eventList : []);
      setRecentBookings(recentPage?.items || []);
      setTotalBookings(recentPage?.total ?? 0);
      setAllBookingsForChart(chartPage?.items || []);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load, reloadKey]);

  const stats = useMemo(() => {
    const upcoming = events.filter((e) => new Date(e.starts_at) > new Date()).length;
    const seats = events.reduce((sum, e) => sum + (e.seats_available || 0), 0);
    return { totalEvents: events.length, upcoming, seats };
  }, [events]);

  const bookingsByCategory = useMemo(() => {
    const categoryByName = new Map(events.map((e) => [e.name, e.category]));
    const counts = new Map();
    for (const b of allBookingsForChart) {
      const cat = categoryByName.get(b.event_name) || 'Other';
      counts.set(cat, (counts.get(cat) || 0) + 1);
    }
    return [...counts.entries()]
      .map(([label, value]) => ({ label, value }))
      .sort((a, b) => b.value - a.value);
  }, [allBookingsForChart, events]);

  const seatsByCategory = useMemo(() => {
    const counts = new Map();
    for (const e of events) counts.set(e.category, (counts.get(e.category) || 0) + (e.seats_available || 0));
    return CATEGORIES.map((c) => ({ label: c.name, value: counts.get(c.name) || 0 })).filter((r) => r.value > 0);
  }, [events]);

  if (loading) {
    return (
      <div role="status" aria-label="Loading dashboard">
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="h-36 animate-pulse rounded-3xl bg-cream-200" />
          ))}
        </div>
        <div className="mt-6">
          <TableSkeleton rows={5} cols={5} />
        </div>
      </div>
    );
  }

  if (error) {
    return <ErrorState title="We couldn't load the dashboard" message={error.message} onRetry={() => setReloadKey((k) => k + 1)} />;
  }

  const maxBookings = Math.max(1, ...bookingsByCategory.map((r) => r.value));
  const maxSeats = Math.max(1, ...seatsByCategory.map((r) => r.value));

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-extrabold tracking-tight text-ink-900">Overview</h2>

      <section aria-label="Key numbers" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard Icon={Ticket} label="Total events" value={stats.totalEvents} hint="Currently listed (upcoming)" />
        <StatCard Icon={CalendarDays} label="Upcoming events" value={stats.upcoming} hint="Starting in the future" />
        <StatCard Icon={MousePointerClick} label="Total bookings" value={totalBookings} hint="Confirmed + cancelled" />
        <StatCard Icon={Users} label="Available seats" value={stats.seats.toLocaleString('en-IN')} hint="Across upcoming events" />
      </section>

      <section aria-label="Analytics" className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-3xl border border-ink-900/5 bg-white p-6 shadow-card">
          <h3 className="font-extrabold text-ink-900">Bookings by category</h3>
          <p className="mt-1 text-[13px] text-ink-500">Latest 100 bookings (confirmed + cancelled).</p>
          <div className="mt-5 space-y-4">
            {bookingsByCategory.length === 0 ? (
              <p className="text-sm text-ink-500">No bookings yet — they will appear here once fans book.</p>
            ) : (
              bookingsByCategory.map((r) => <BarRow key={r.label} label={r.label} value={r.value} max={maxBookings} />)
            )}
          </div>
        </div>
        <div className="rounded-3xl border border-ink-900/5 bg-white p-6 shadow-card">
          <h3 className="font-extrabold text-ink-900">Open seats by category</h3>
          <p className="mt-1 text-[13px] text-ink-500">Seats still available across upcoming events.</p>
          <div className="mt-5 space-y-4">
            {seatsByCategory.length === 0 ? (
              <p className="text-sm text-ink-500">No upcoming events with open seats.</p>
            ) : (
              seatsByCategory.map((r) => <BarRow key={r.label} label={r.label} value={r.value} max={maxSeats} />)
            )}
          </div>
        </div>
      </section>

      <section aria-label="Recent bookings">
        <div className="mb-3 flex items-center justify-between gap-3">
          <h3 className="text-lg font-extrabold text-ink-900">Recent bookings</h3>
          <Link to="/admin/bookings" className="inline-flex items-center gap-1 text-sm font-bold text-brand-600 hover:underline">
            View all <ArrowRight className="h-4 w-4" aria-hidden />
          </Link>
        </div>
        <DataTable
          caption="Recent bookings"
          rows={recentBookings}
          columns={[
            { key: 'id', label: 'Booking', render: (b) => <span className="font-bold text-ink-900">#{String(b.id).padStart(4, '0')}</span> },
            { key: 'email', label: 'User', render: (b) => b.user_email },
            { key: 'event', label: 'Event', render: (b) => <span className="font-semibold text-ink-900">{b.event_name}</span> },
            { key: 'tickets', label: 'Tickets', render: (b) => b.tickets },
            { key: 'total', label: 'Total', render: (b) => formatPaise(b.total_price) },
            { key: 'status', label: 'Status', render: (b) => <StatusBadge status={b.status} /> },
          ]}
        />
        {recentBookings.length === 0 && <p className="mt-3 text-sm text-ink-500">No bookings yet.</p>}
      </section>

      <section aria-label="Upcoming events">
        <div className="mb-3 flex items-center justify-between gap-3">
          <h3 className="text-lg font-extrabold text-ink-900">Upcoming events</h3>
          <Link to="/admin/events" className="inline-flex items-center gap-1 text-sm font-bold text-brand-600 hover:underline">
            Manage events <ArrowRight className="h-4 w-4" aria-hidden />
          </Link>
        </div>
        <DataTable
          caption="Upcoming events"
          rows={events.slice(0, 5)}
          columns={[
            { key: 'name', label: 'Event', render: (e) => <span className="font-semibold text-ink-900">{e.name}</span> },
            { key: 'starts', label: 'Starts', render: (e) => formatDateTime(e.starts_at) },
            { key: 'venue', label: 'Venue', render: (e) => e.venue },
            { key: 'seats', label: 'Seats left', render: (e) => e.seats_available },
            { key: 'price', label: 'Price', render: (e) => formatPaise(e.ticket_price) },
          ]}
        />
        {events.length === 0 && <p className="mt-3 text-sm text-ink-500">No upcoming events. Add your first from “Add Event”.</p>}
      </section>
    </div>
  );
}
