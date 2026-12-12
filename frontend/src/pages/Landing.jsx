import { useCallback, useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { ArrowRight, CalendarSearch, ShieldCheck, TicketCheck } from 'lucide-react';
import CategoryCard from '../components/CategoryCard';
import EventCard from '../components/EventCard';
import MagneticCarousel from '../components/MagneticCarousel';
import Typewriter from '../components/Typewriter';
import SearchBar from '../components/SearchBar';
import Button from '../components/Button';
import { EmptyState, ErrorState, SkeletonGrid } from '../components/States';
import { CATEGORIES, CATEGORY_IMAGES, HERO_IMAGES } from '../data/categories';
import { api } from '../lib/api';

const CAROUSEL_ITEMS = [
  { src: CATEGORY_IMAGES.Concerts, label: 'Concerts', sublabel: 'Live nights & loud choruses', href: '/events?category=Concerts' },
  { src: CATEGORY_IMAGES.Theatre, label: 'Theatre', sublabel: 'Stories told live on stage', href: '/events?category=Theatre' },
  { src: CATEGORY_IMAGES.Sports, label: 'Sports', sublabel: 'Matchdays & marathon mornings', href: '/events?category=Sports' },
  { src: CATEGORY_IMAGES.Conferences, label: 'Conferences', sublabel: 'Big ideas, bigger rooms', href: '/events?category=Conferences' },
  { src: CATEGORY_IMAGES.Workshops, label: 'Workshops', sublabel: 'Small rooms, real skills', href: '/events?category=Workshops' },
  { src: HERO_IMAGES.left, label: 'All events', sublabel: 'Everything upcoming, one list', href: '/events' },
];

export default function Landing() {
  const navigate = useNavigate();
  const location = useLocation();
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    if (location.hash === '#categories') {
      document.getElementById('categories')?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [location.hash]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.events.list({ limit: 8, offset: 0 });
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

  const handleSearch = (values) => {
    const params = new URLSearchParams();
    if (values.q) params.set('q', values.q);
    if (values.venue) params.set('venue', values.venue);
    if (values.category) params.set('category', values.category);
    if (values.date) {
      params.set('start_date', values.date);
      params.set('end_date', values.date);
    }
    navigate(`/events${params.toString() ? `?${params}` : ''}`);
  };

  const trending = events.slice(0, 4);
  const upcoming = events.slice(4, 8);

  return (
    <main>
      {/* ---------- Hero ---------- */}
      <section className="relative overflow-hidden">
        <div className="relative mx-auto w-full max-w-7xl px-4 pb-14 pt-12 sm:px-6 lg:px-8 lg:pt-20">
          <p className="text-center text-sm font-bold uppercase tracking-[0.18em] text-ink-500">
            EventFlow — book without the oversell stress
          </p>
          <h1 className="mx-auto mt-4 max-w-3xl text-center text-5xl leading-[1.05] text-ink-900 sm:text-6xl lg:text-7xl">
            Discover Experiences.
            <span className="block italic text-brand-600">
              <Typewriter
                prefix="Create "
                texts={['Memories.', 'Moments.', 'Stories.', 'Legends.']}
                typeSpeed={75}
                deleteSpeed={45}
                holdMs={1800}
              />
            </span>
          </h1>
          <p className="mx-auto mt-5 max-w-xl text-center text-base leading-relaxed text-ink-500 sm:text-lg">
            Concerts, conferences, matchdays and workshops — search, book in seconds, and know
            your seats are guaranteed the moment we confirm.
          </p>

          <div className="mx-auto mt-8 max-w-4xl">
            <SearchBar onSearch={handleSearch} />
          </div>

          <div className="mx-auto mt-10 max-w-5xl">
            <MagneticCarousel items={CAROUSEL_ITEMS} ariaLabel="Browse event categories" />
            <p className="mt-2 text-center text-[13px] text-ink-400">
              Hover a poster to magnify it — click to preview, then explore.
            </p>
          </div>
        </div>
      </section>

      {/* ---------- Categories ---------- */}
      <section id="categories" className="scroll-mt-24 border-y border-ink-900/5 bg-white">
        <div className="mx-auto w-full max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div>
              <h2 className="text-3xl font-extrabold tracking-tight text-ink-900">Browse by category</h2>
              <p className="mt-1.5 text-ink-500">Five ways to fill your calendar this season.</p>
            </div>
            <Link to="/events" className="group inline-flex items-center gap-1.5 text-sm font-bold text-brand-600 hover:text-brand-700">
              View all events <ArrowRight className="h-4 w-4 transition group-hover:translate-x-0.5" aria-hidden />
            </Link>
          </div>
          <div className="mt-7 grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
            {CATEGORIES.map((c) => (
              <CategoryCard key={c.name} category={c} />
            ))}
            <Link
              to="/events"
              className="group flex min-h-44 flex-col justify-between rounded-2xl bg-ink-900 p-5 text-white shadow-card transition duration-300 hover:-translate-y-0.5 hover:bg-brand-600 hover:shadow-lift"
            >
              <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-white/20">
                <CalendarSearch className="h-5 w-5" aria-hidden />
              </span>
              <span>
                <span className="block text-xl font-extrabold">Everything</span>
                <span className="mt-1 block text-sm leading-snug text-white/85">
                  Not sure yet? See every upcoming event in one place.
                </span>
              </span>
            </Link>
          </div>
        </div>
      </section>

      {/* ---------- Trending / Upcoming ---------- */}
      <section className="mx-auto w-full max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
        {loading ? (
          <>
            <SectionHeading title="Trending events" />
            <SkeletonGrid count={4} />
          </>
        ) : error ? (
          <ErrorState
            title="We couldn't load events"
            message={error.message}
            onRetry={() => setReloadKey((k) => k + 1)}
          />
        ) : events.length === 0 ? (
          <EmptyState
            title="No upcoming events yet"
            message="New events are being added all the time. Check back soon — or be the first to list one from the admin dashboard."
            actionLabel="Browse anyway"
            onAction={() => navigate('/events')}
          />
        ) : (
          <>
            <SectionHeading title="Trending events" subtitle="Closest to selling out — grab your seats while they last." />
            <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
              {trending.map((e) => (
                <EventCard key={e.id} event={e} />
              ))}
            </div>
            {upcoming.length > 0 && (
              <>
                <div className="mt-14">
                  <SectionHeading title="Upcoming events" subtitle="More on the calendar after the trending rush." />
                </div>
                <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
                  {upcoming.map((e) => (
                    <EventCard key={e.id} event={e} />
                  ))}
                </div>
              </>
            )}
            <div className="mt-10 text-center">
              <Link to="/events">
                <Button size="lg" variant="outline" className="bg-white">
                  Explore all events <ArrowRight className="h-4 w-4" aria-hidden />
                </Button>
              </Link>
            </div>
          </>
        )}
      </section>

      {/* ---------- How it works ---------- */}
      <section className="border-y border-ink-900/5 bg-white/60">
        <div className="mx-auto grid w-full max-w-7xl gap-8 px-4 py-12 sm:px-6 md:grid-cols-3 lg:px-8">
          {[
            {
              Icon: CalendarSearch,
              title: '1. Find your event',
              text: 'Search by name, venue, category or date — and filter by price until the right night shows up.',
            },
            {
              Icon: TicketCheck,
              title: '2. Book with certainty',
              text: 'Choose how many tickets and confirm. Seats are reserved atomically by the backend — never oversold, even at peak rush.',
            },
            {
              Icon: ShieldCheck,
              title: '3. Manage anytime',
              text: 'Changed plans? Cancel confirmed bookings (before the event starts) from My Bookings and your seats are released instantly.',
            },
          ].map(({ Icon, title, text }) => (
            <div key={title} className="flex gap-4">
              <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
                <Icon className="h-6 w-6" aria-hidden />
              </span>
              <div>
                <h3 className="font-extrabold text-ink-900">{title}</h3>
                <p className="mt-1 text-sm leading-relaxed text-ink-500">{text}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* ---------- CTA ---------- */}
      <section className="mx-auto w-full max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
        <div className="rounded-[2rem] border border-ink-900/10 bg-cream-200 px-6 py-12 text-center shadow-card sm:px-10">
          <h2 className="text-3xl text-ink-900 sm:text-4xl">Ready for your next night out?</h2>
          <p className="mx-auto mt-3 max-w-lg text-ink-500">
            Create a free account, book in under a minute, and never miss the good seats again.
          </p>
          <div className="mt-7 flex flex-wrap justify-center gap-3">
            <Link to="/register">
              <Button size="lg">Get started free</Button>
            </Link>
            <Link to="/events">
              <Button size="lg" variant="outline" className="bg-white">
                Explore events
              </Button>
            </Link>
          </div>
        </div>
      </section>
    </main>
  );
}

function SectionHeading({ title, subtitle }) {
  return (
    <div className="mb-7">
      <h2 className="text-3xl font-extrabold tracking-tight text-ink-900">{title}</h2>
      {subtitle && <p className="mt-1.5 text-ink-500">{subtitle}</p>}
    </div>
  );
}
