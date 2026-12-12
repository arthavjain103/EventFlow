import { useState } from 'react';
import { CalendarDays, MapPin, Search, Tag } from 'lucide-react';
import { CATEGORY_NAMES } from '../data/categories';
import Button from './Button';

/** Hero search: name, location (venue), category, date. Submits via onSearch(values). */
export default function SearchBar({ initial = {}, onSearch }) {
  const [values, setValues] = useState({
    q: initial.q || '',
    venue: initial.venue || '',
    category: initial.category || '',
    date: initial.date || '',
  });

  const set = (key) => (e) => setValues((v) => ({ ...v, [key]: e.target.value }));

  const submit = (e) => {
    e.preventDefault();
    onSearch?.(values);
  };

  const fieldWrap = 'relative flex-1';
  const iconCls = 'pointer-events-none absolute left-3.5 top-1/2 h-4.5 w-4.5 -translate-y-1/2 text-ink-400';
  const inputCls =
    'h-12 w-full rounded-xl border-0 bg-cream-100/70 pl-10 pr-3 text-[15px] text-ink-900 placeholder:text-ink-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-brand-500/40';

  return (
    <form
      onSubmit={submit}
      role="search"
      aria-label="Search events"
      className="flex flex-col gap-2 rounded-2xl border border-ink-900/10 bg-white p-2.5 shadow-card sm:flex-row sm:items-center sm:rounded-full"
    >
      <div className={fieldWrap}>
        <Search className={iconCls} aria-hidden />
        <label htmlFor="hero-q" className="sr-only">Event name</label>
        <input id="hero-q" type="search" value={values.q} onChange={set('q')} placeholder="Event name" className={inputCls} />
      </div>
      <div className={fieldWrap}>
        <MapPin className={iconCls} aria-hidden />
        <label htmlFor="hero-venue" className="sr-only">Location</label>
        <input id="hero-venue" type="search" value={values.venue} onChange={set('venue')} placeholder="Location / venue" className={inputCls} />
      </div>
      <div className={fieldWrap}>
        <Tag className={iconCls} aria-hidden />
        <label htmlFor="hero-category" className="sr-only">Category</label>
        <select id="hero-category" value={values.category} onChange={set('category')} className={inputCls}>
          <option value="">All categories</option>
          {CATEGORY_NAMES.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
      </div>
      <div className={fieldWrap}>
        <CalendarDays className={iconCls} aria-hidden />
        <label htmlFor="hero-date" className="sr-only">Date</label>
        <input id="hero-date" type="date" value={values.date} onChange={set('date')} className={inputCls} />
      </div>
      <Button type="submit" size="lg" className="shrink-0 rounded-full px-7">
        <Search className="h-4.5 w-4.5" aria-hidden /> Search
      </Button>
    </form>
  );
}
