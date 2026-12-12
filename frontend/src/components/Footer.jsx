import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Facebook, Instagram, Linkedin, Ticket, Twitter } from 'lucide-react';
import { useToast } from '../context/ToastContext';

export default function Footer() {
  const toast = useToast();
  const [email, setEmail] = useState('');

  const subscribe = (e) => {
    e.preventDefault();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      toast.error('Please enter a valid email address to subscribe.');
      return;
    }
    toast.success(`You\u2019re on the list — event picks will land in ${email.trim()}.`);
    setEmail('');
  };

  return (
    <footer className="bg-night-900 text-cream-100">
      <div className="mx-auto grid w-full max-w-7xl gap-10 px-4 py-14 sm:px-6 md:grid-cols-[1.4fr_1fr_1fr] lg:px-8">
        <div>
          <Link to="/" className="flex items-center gap-2.5" aria-label="EventFlow home">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-500 text-white">
              <Ticket className="h-5 w-5" aria-hidden />
            </span>
            <span className="text-lg font-extrabold tracking-tight text-white">
              Event<span className="text-brand-500">Flow</span>
            </span>
          </Link>
          <p className="mt-4 max-w-sm text-sm leading-relaxed text-cream-100/70">
            Stay event-ready. Discover concerts, conferences, sports, theatre and workshops near
            you — and book in seconds, with seats that can never be oversold.
          </p>
          <form onSubmit={subscribe} className="mt-6 flex max-w-sm gap-2">
            <label htmlFor="footer-email" className="sr-only">
              Email for event updates
            </label>
            <input
              id="footer-email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Your email"
              className="h-11 w-full rounded-xl border border-white/15 bg-white/10 px-3.5 text-sm text-white placeholder:text-cream-100/50 focus:border-brand-500 focus:outline-none"
            />
            <button
              type="submit"
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-brand-500 text-white transition hover:bg-brand-600"
              aria-label="Subscribe to event updates"
            >
              <ArrowRight className="h-5 w-5" aria-hidden />
            </button>
          </form>
        </div>

        <nav aria-label="Footer">
          <h3 className="text-sm font-bold uppercase tracking-wider text-white">Explore</h3>
          <ul className="mt-4 space-y-2.5 text-sm text-cream-100/75">
            <li><Link className="transition hover:text-white" to="/">Home</Link></li>
            <li><Link className="transition hover:text-white" to="/events">Events</Link></li>
            <li><Link className="transition hover:text-white" to="/my-bookings">My Bookings</Link></li>
            <li><Link className="transition hover:text-white" to="/register">Create account</Link></li>
          </ul>
        </nav>

        <div>
          <h3 className="text-sm font-bold uppercase tracking-wider text-white">Company</h3>
          <ul className="mt-4 space-y-2.5 text-sm text-cream-100/75">
            <li>About EventFlow</li>
            <li>Contact: hello@eventflow.app</li>
            <li>Help &amp; refunds: bookings can be cancelled before an event starts</li>
          </ul>
          <div className="mt-5 flex gap-2">
            {[
              { Icon: Facebook, label: 'EventFlow on Facebook' },
              { Icon: Instagram, label: 'EventFlow on Instagram' },
              { Icon: Twitter, label: 'EventFlow on Twitter' },
              { Icon: Linkedin, label: 'EventFlow on LinkedIn' },
            ].map(({ Icon, label }) => (
              <a
                key={label}
                href="#"
                aria-label={label}
                onClick={(e) => e.preventDefault()}
                className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/10 text-cream-100 transition hover:bg-brand-500 hover:text-white"
              >
                <Icon className="h-4.5 w-4.5" aria-hidden />
              </a>
            ))}
          </div>
        </div>
      </div>
      <div className="border-t border-white/10">
        <div className="mx-auto flex w-full max-w-7xl flex-col items-center justify-between gap-2 px-4 py-5 text-xs text-cream-100/50 sm:flex-row sm:px-6 lg:px-8">
          <p>© {new Date().getFullYear()} EventFlow. All rights reserved.</p>
          <p>Zero-oversell booking, powered by atomic seat reservation.</p>
        </div>
      </div>
    </footer>
  );
}
