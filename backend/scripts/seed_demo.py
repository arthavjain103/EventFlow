"""
Seed demo data for the EventFlow frontend demo.

Creates (idempotently, by email / event_code):
- admin@eventflow.app / Admin@1234  (role=admin)
- demo@eventflow.app  / User@1234   (role=user)
- sam@eventflow.app   / User@1234   (role=user, extra bookings)
- Sample upcoming events across all categories, incl. low-seat and
  sold-out states, plus a handful of bookings (one cancelled).

Run from the backend directory (Postgres must be up, e.g. `docker compose up -d`):
    python scripts/seed_demo.py
"""
import asyncio
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models import Base
from app.core.database import engine
from app.models.booking import Booking
from app.models.event import Event
from app.models.user import User

IMG = {
    "concert": "https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3?auto=format&fit=crop&w=1200&q=80",
    "concert2": "https://images.unsplash.com/photo-1501281668745-f7f57925c3b4?auto=format&fit=crop&w=1200&q=80",
    "conference": "https://images.unsplash.com/photo-1540575467063-178a50c2df87?auto=format&fit=crop&w=1200&q=80",
    "conference2": "https://images.unsplash.com/photo-1505373877841-8d25f7d46678?auto=format&fit=crop&w=1200&q=80",
    "sports": "https://images.unsplash.com/photo-1461896836934-ffe607ba8211?auto=format&fit=crop&w=1200&q=80",
    "theatre": "https://images.unsplash.com/photo-1507924538820-ede94a04019d?auto=format&fit=crop&w=1200&q=80",
    "workshop": "https://images.unsplash.com/photo-1517245386807-bb43f82c33c4?auto=format&fit=crop&w=1200&q=80",
}


def future(days: int, hour: int = 19) -> datetime:
    base = datetime.now(timezone.utc) + timedelta(days=days)
    return base.replace(hour=hour, minute=0, second=0, microsecond=0)


EVENTS = [
    # code, name, venue, category, days, hour, price_paise, seats, img, description
    ("EVF-LIVE-01", "Neon Nights: Indie Live", "Skyline Arena, Mumbai", "Concerts", 4, 20, 149900, 6, "concert",
     "An indie-rock supergroup under full production lighting. Three opening acts, a 90-minute headline set, and a crowd that sings every chorus. Doors at 6:30 PM."),
    ("EVF-TECH-02", "FutureStack Summit 2026", "Whitefield Convention Centre, Bengaluru", "Conferences", 9, 9, 299900, 140, "conference",
     "Two days of keynotes and deep-dive sessions on AI infrastructure, product engineering and design systems — with founders, staff engineers and community talks."),
    ("EVF-SPORT-03", "City Marathon — 10K Run", "Marine Drive, Mumbai", "Sports", 6, 6, 49900, 320, "sports",
     "A sunrise 10K along the bay with pacers, hydration stations and a finish-line festival. Bib collection opens at 5 AM; baggage drop available."),
    ("EVF-THR-04", "The Glass Menagerie", "Prithvi Theatre, Mumbai", "Theatre", 12, 19, 89900, 0, "theatre",
     "A luminous revival of Tennessee Williams' memory play, staged with live strings. One intermission. Late seating at the house manager's discretion."),
    ("EVF-WS-05", "Hands-On AI Prototyping", "WeWork Galaxy, Pune", "Workshops", 3, 11, 199900, 18, "workshop",
     "Build and ship an AI prototype in one afternoon: prompt design, tooling, evaluation and a demo showcase. Laptop required; materials and credits provided."),
    ("EVF-LIVE-06", "Sufi & Strings Evening", "Kamani Auditorium, New Delhi", "Concerts", 16, 19, 99900, 85, "concert2",
     "An evening where classical strings meet Sufi poetry — curated compositions, two vocalists and a chamber ensemble under one roof."),
    ("EVF-CONF-07", "Design Systems Conf", "Hitex Exhibition Centre, Hyderabad", "Conferences", 21, 10, 249900, 210, "conference2",
     "Teams from product companies share how their design systems scale: tokens, theming, accessibility and the politics of adoption. Includes a portfolio-review lounge."),
    ("EVF-SPORT-08", "Pro Kabaddi Nights — Final", "Gachibowli Indoor Stadium, Hyderabad", "Sports", 25, 20, 79900, 450, "sports",
     "The season final under lights: raiders, holds and a roaring home crowd. Gates open two hours early with fan zones and food streets."),
]


async def get_or_create_user(session, name: str, email: str, password: str, role: str) -> User:
    user = (await session.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user is None:
        user = User(name=name, email=email, password_hash=hash_password(password), role=role)
        session.add(user)
        await session.flush()
        print(f"created user {email} ({role})")
    return user


async def main() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        await get_or_create_user(session, "EventFlow Admin", "admin@eventflow.app", "Admin@1234", "admin")
        demo = await get_or_create_user(session, "Demo User", "demo@eventflow.app", "User@1234", "user")
        sam = await get_or_create_user(session, "Sam Rivera", "sam@eventflow.app", "User@1234", "user")
        await session.commit()

        events_by_code = {}
        for code, name, venue, category, days, hour, price, seats, img_key, desc in EVENTS:
            event = (await session.execute(select(Event).where(Event.event_code == code))).scalar_one_or_none()
            if event is None:
                event = Event(
                    event_code=code,
                    name=name,
                    venue=venue,
                    category=category,
                    description=desc,
                    image_url=IMG[img_key],
                    starts_at=future(days, hour),
                    ticket_price=price,
                    seats_available=seats,
                )
                session.add(event)
                await session.flush()
                print(f"created event {code}: {name}")
            events_by_code[code] = event
        await session.commit()

        # A few bookings (idempotent by user+event+tickets fingerprint check on user+event).
        async def ensure_booking(user: User, code: str, tickets: int, status: str = "confirmed"):
            event = events_by_code[code]
            existing = (
                await session.execute(
                    select(Booking).where(
                        Booking.user_id == user.id,
                        Booking.event_id == event.id,
                        Booking.tickets == tickets,
                        Booking.status == status,
                    )
                )
            ).scalars().first()
            if existing:
                return
            booking = Booking(
                user_id=user.id,
                event_id=event.id,
                tickets=tickets,
                total_price=event.ticket_price * tickets,
                status=status,
                booked_at=datetime.now(timezone.utc) - timedelta(days=1),
                cancelled_at=datetime.now(timezone.utc) if status == "cancelled" else None,
            )
            session.add(booking)
            print(f"created booking user={user.email} event={code} tickets={tickets} status={status}")

        await ensure_booking(demo, "EVF-LIVE-01", 2)
        await ensure_booking(demo, "EVF-WS-05", 1)
        await ensure_booking(sam, "EVF-SPORT-03", 2)
        await ensure_booking(sam, "EVF-CONF-07", 1)
        await ensure_booking(sam, "EVF-LIVE-06", 3, status="cancelled")
        await session.commit()

    await engine.dispose()
    print("seed complete")


if __name__ == "__main__":
    asyncio.run(main())
