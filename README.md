# EventFlow

Event ticket booking system with zero overselling guarantee.

## Stack

- **Backend**: Python + FastAPI + Pydantic
- **Database**: PostgreSQL + SQLAlchemy 2.0 + Alembic
- **Frontend**: React + Vite + Tailwind CSS
- **Auth**: JWT + Argon2 + Role-based access
- **Testing**: Pytest + HTTPX + Testcontainers
- **CI/CD**: Docker Compose + GitHub Actions

## Features

- User authentication (register/login)
- Admin-only event CRUD
- Event search with filters (name, venue, category, date range, price range)
- Booking with concurrency control (zero overselling)
- Booking cancellation with seat restoration
- Add seats to existing booking
- QR code ticket verification
- Idempotency for safe retries
- Transactional outbox pattern

## Setup

### Prerequisites

(To be documented)

### Installation

(To be documented)

### Running Locally

(To be documented)

### Database Migrations

(To be documented)

## Architecture

See detailed documentation:
- [Architecture Overview](docs/architecture.md)
- [Database Design](docs/database-design.md)

### Key Design Decisions

1. **Concurrency**: Atomic `UPDATE ... WHERE` for zero overselling
2. **Idempotency**: Client-provided keys cached for 24h
3. **Transactional Outbox**: Exactly-once event publishing
4. **Soft Delete**: Events retain bookings for audit trail
5. **Price Immutability**: Store price at booking time
6. **Integer Paise**: Avoid floating-point precision errors

## Test Report

### Test Coverage

(To be populated after implementation)

### Concurrency Test Results

**Requirement**: 5 seats + 20 parallel booking requests = exactly 5 succeed

(To be verified with Pytest + Testcontainers)

## My AI Usage

### AI-Assisted Development

This project was developed with AI assistance. This section documents:
- Architectural decisions made with AI input
- Code generation prompts and their outputs
- Challenges solved through AI collaboration
- Lessons learned from AI-assisted development

(To be documented during implementation)

## License

(To be added)
