import { AUTH_PANEL_IMAGE, imageFallback } from '../data/categories';
import { Logo } from '../components/Navbar';

/** Split-screen shell for Login/Register: form left, imagery right. */
export default function AuthLayout({ title, subtitle, children }) {
  return (
    <div className="mx-auto grid w-full max-w-6xl flex-1 items-center gap-8 px-4 py-10 sm:px-6 lg:grid-cols-[1fr_1.05fr] lg:gap-14 lg:px-8 lg:py-14">
      <div className="min-w-0">
        <div className="mb-8 lg:hidden">
          <Logo />
        </div>
        <h1 className="text-3xl font-extrabold tracking-tight text-ink-900 sm:text-4xl">{title}</h1>
        {subtitle && <p className="mt-2.5 max-w-md text-[15px] leading-relaxed text-ink-500">{subtitle}</p>}
        <div className="mt-7">{children}</div>
      </div>
      <div className="relative hidden overflow-hidden rounded-[2rem] shadow-lift lg:block" aria-hidden>
        <img
          src={AUTH_PANEL_IMAGE}
          alt=""
          onError={(e) => {
            e.currentTarget.src = imageFallback('auth-panel');
          }}
          className="h-[560px] w-full object-cover"
        />
        <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-ink-950/70 via-ink-950/25 to-transparent p-7 pt-20">
          <p className="text-xl font-extrabold leading-snug text-white">
            Your next favourite night
            <br />
            is already on sale.
          </p>
          <p className="mt-1.5 max-w-sm text-sm text-white/80">
            Book in seconds — the backend guarantees your seats can never be oversold.
          </p>
        </div>
      </div>
    </div>
  );
}
