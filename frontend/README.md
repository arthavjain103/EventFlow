# EventFlow Frontend

React + Vite + Tailwind CSS (v4) SPA for the EventFlow ticket-booking
backend. Production build verified; talks to the real FastAPI API — no
mock data paths.

## Run locally

Prerequisites: Docker (for Postgres), Python backend deps installed.

```bash
# 1. Database (host port 5433 — avoids clashing with a local Postgres on 5432)
docker compose up -d postgres

# 2. Backend (from repo root's backend/ directory, venv activated)
cd backend
python scripts/seed_demo.py          # optional: demo users + events (idempotent)
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 3. Frontend (new terminal)
cd frontend
npm install
npm run dev                          # http://127.0.0.1:5173 (proxies /api -> :8000)
```

Open http://127.0.0.1:5173 — landing, Explore, event details, booking,
My Bookings, and the admin area are fully wired to the API.

**Demo accounts** (created by `backend/scripts/seed_demo.py`):
| Role | Email | Password |
|---|---|---|
| Admin | admin@eventflow.app | Admin@1234 |
| User | demo@eventflow.app | User@1234 |

The Login page also has one-click demo-fill buttons (they only pre-fill
the form; login goes through the real API).

## Design system

Editorial, restrained direction (deliberately anti "AI slop"):

- **Type:** Fraunces (serif display, headings) + Inter (UI/body).
- **Colour:** warm-grey paper background (`#f2f1ed`), near-black ink,
  single muted burnt-orange accent (`#d9480f`) used sparingly for links,
  prices and urgency. Primary buttons are black.
- **Surfaces:** white cards with hairline borders and very light shadows;
  radius ≤ 16px on cards. Alternating white/grey section bands instead
  of decorative gradients/blobs.
- **Hero:** `MagneticCarousel` — image bars that magnify toward the
  cursor (macOS-dock style); click a poster to expand it (others blur),
  with an Explore link per category. Keyboard operable, Esc to close,
  reduced-motion respected. Plus a `Typewriter` headline effect
  ("Create Memories / Moments / Stories / Legends") with a CSS-blinking
  cursor and a screen-reader-friendly static fallback.
- Tokens live in `src/index.css` (`@theme`); components in
  `src/components/` (Navbar, Footer, EventCard, CategoryCard, SearchBar,
  FilterPanel, TicketQuantitySelector, BookingCard, DataTable,
  StatusBadge, Modal/ConfirmationDialog, Toast, FormInput family,
  EmptyState/ErrorState/skeletons, Pagination, MagneticCarousel).

## Structure

```
src/
  lib/api.js          # centralized API service + error mapping (401/403/404/409/422/500)
  lib/format.js       # paise→₹, dates, seats labels
  data/categories.js  # canonical categories, imagery, blurbs
  context/            # AuthContext (JWT + /auth/me), ToastContext
  components/         # reusable UI (see above)
  pages/              # Landing, Login, Register, ExploreEvents,
                      # EventDetails, MyBookings,
                      # admin/{AdminLayout,AdminOverview,AdminEvents,
                      #        AdminEventForm,AdminBookings}
```

Routes: `/`, `/events`, `/events/:id`, `/login`, `/register`,
`/my-bookings` (auth), `/admin/*` (admin only — non-admins get a 403
panel, guests are redirected to login).

## Notes

- Prices are integer paise in the API; the UI converts ₹ ↔ paise.
- Events have optional `description`/`image_url` on the backend; when
  absent the UI falls back to category imagery/blurbs.
- Bookings are only shown as successful after the API confirms (201);
  409 responses refresh seat availability from the server.
- `npm run build` produces `dist/`; `npm run preview` serves it with
  the same `/api` proxy to the backend.
