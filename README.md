# Stubs: Event Ticket Booking System

A full-stack app for browsing upcoming events and booking tickets. Every event is drawn as a physical
ticket stub: the colour tells you the category, the perforated stub holds the price and the action.

- **Backend:** Python 3.13, FastAPI, SQLAlchemy 2, PostgreSQL, JWT auth (Argon2 password hashing)
- **Frontend:** React 19, Vite, Tailwind CSS 4, HTML5/CSS3, React Router
- **Tests:** pytest against a real PostgreSQL database (64 tests, 99% coverage) and Vitest (11 tests)

## Features

| Area | What it does |
|---|---|
| Auth | Register, log in, JWT bearer tokens. Emails listed in `ADMIN_EMAILS` become admins when they register. |
| Events | Admins add, edit and delete events and add seats. Everyone logged in sees upcoming events. Event codes are unique (case-insensitive). |
| Search | Filter by name, venue, category, date range and price range (combinable). |
| Booking | Choose a ticket count (whole number, at least 1, at most the seats left). The total uses the price at booking time. Started and sold-out events can't be booked. |
| My bookings | Lists your bookings. You can cancel a confirmed booking until the event starts; the tickets return to the seats available. |

### Business rules and how they are enforced

- **Unique event code:** checked in the service and backed by a database unique constraint. Create and update both return `409`.
- **Ticket count:** `422` for anything that is not a whole number of at least 1 (strict integer validation, so `1.5`, `"2"` and `true` are rejected) and for counts above the seats left. Seats never change on a rejected request.
- **No past events:** booking an event that has started returns `409`.
- **Booking record:** user, event, tickets, total price (price at booking time x tickets), booking time and status (`confirmed` or `cancelled`).
- **Cancellation:** only the owner (`403` otherwise), only before the event starts, never twice (`409`). Tickets go back to the event.
- **No overselling:** the event row is locked (`SELECT ... FOR UPDATE`) while seats change. A 10-thread test proves 5 seats can only be sold 5 times.
- Deleting an event that has bookings is refused with `409`.

## Run it locally

You need Python 3.11+, Node 20+ and PostgreSQL 14+ (Docker is the easiest way to get it).

### 1. Database

```bash
docker compose up -d        # PostgreSQL on localhost:5432 with databases "ticketing" and "ticketing_test"
```

No Docker? Create the user and databases yourself:

```sql
CREATE USER tickets WITH PASSWORD 'tickets' SUPERUSER;
CREATE DATABASE ticketing OWNER tickets;
CREATE DATABASE ticketing_test OWNER tickets;
```

### 2. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                 # adjust if your database settings differ
python -m scripts.seed                               # optional demo data and users
uvicorn app.main:app --reload --port 8000
```

API docs: <http://localhost:8000/docs>. Tables are created automatically on startup.

Demo logins after seeding (password `password123`): `admin@example.com` (admin) and `alice@example.com`.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev                                          # http://localhost:5173, proxies /api to port 8000
```

Set `VITE_API_TARGET` if the API runs elsewhere, and `VITE_CURRENCY` (default `USD`) to change the currency shown.

### 4. Tests

```bash
cd backend && pytest --cov=app        # needs the "ticketing_test" database
cd frontend && npm test
```

See [docs/TEST_REPORT.md](docs/TEST_REPORT.md) for the full results.

## API

All endpoints except register and login need `Authorization: Bearer <token>`.

| Method | Path | Notes |
|---|---|---|
| POST | `/api/auth/register`, `/api/auth/login` | login returns `access_token` and the user |
| GET | `/api/auth/me` | current user |
| GET | `/api/events` | upcoming events, soonest first |
| GET | `/api/events/search` | `name`, `venue`, `category`, `date_from`, `date_to`, `min_price`, `max_price` |
| GET | `/api/events/{id}` | one event |
| POST / PUT / DELETE | `/api/events`, `/api/events/{id}` | admin only |
| POST | `/api/events/{id}/add-seats` | admin only, body `{ "seats": 50 }` |
| POST | `/api/events/{id}/book` | body `{ "tickets": 2 }` |
| GET | `/api/bookings/me` | your bookings, newest first, with `can_cancel` |
| POST | `/api/bookings/{id}/cancel` | owner only |

## Project structure

```
backend/app/
  routers/    thin HTTP layer (auth, events, bookings)
  services/   business rules (auth_service, event_service, booking_service)
  models.py   SQLAlchemy models        schemas.py  request/response validation
  deps.py     auth dependencies        errors.py   domain errors -> HTTP status in one place
backend/tests/   pytest suites written before the code they test
frontend/src/    pages, components, API client, auth context, Vitest tests
```

Routers stay thin, services own the rules and raise domain errors, and one handler turns those into HTTP
responses. Auth and persistence are injected through FastAPI dependencies, which keeps each layer easy to test.

## Screenshots

| | |
|---|---|
| ![Events](docs/screenshots/03-events.png) | ![Search](docs/screenshots/04-search.png) |
| ![Book dialog](docs/screenshots/05-book-dialog.png) | ![My bookings](docs/screenshots/07-my-bookings.png) |
| ![Admin](docs/screenshots/08-admin.png) | ![Mobile](docs/screenshots/10-mobile-events.png) |

More in [docs/screenshots](docs/screenshots): login, register and the admin add-event form.

## Test-driven development

Backend features were built test-first. Each feature has a `test(...)` commit with failing tests
followed by a `feat(...)` commit that makes them pass: auth, events, bookings and search. Small clean-ups were folded into the green commits rather than made as separate refactor commits. Run
`git log --oneline` to see the sequence.

## Known limitations

- Tables are created on startup instead of through migrations (Alembic would be the next step for a real deployment).
- Admins are chosen by email through `ADMIN_EMAILS`; there is no admin management screen.
- Tokens live in `localStorage` for simplicity; a production app would prefer HttpOnly cookies.
- No payment step: booking confirms immediately.

## My AI Usage

> This section describes how AI was used on this project. Review it and edit it so it matches your own experience before you submit.

**Tools used:** Claude (Claude Sonnet 5.5, Anthropic) through claude.ai with file and shell tools.

**How it was used:**

- Chose the stack with Claude's help (FastAPI, PostgreSQL, React with Tailwind) and settled the API design from the kata brief.
- Claude wrote the failing tests first for each backend feature (auth, events, bookings, search), then the implementation that made them pass. Each step is a separate commit with a Claude co-author trailer.
- Claude generated the React components and styling from a design brief (the ticket-stub concept), the seed script, docker-compose file and this README.
- Claude ran the test suites, a concurrency test, a production build and a browser run to capture the screenshots, and fixed what they found. One example is a bookings screen that showed a bogus seat count.

**Reflection:**

- Writing tests before implementation kept the business rules explicit (ticket counts, started events, cancellation) and caught edge cases such as strict integer validation and double cancellation.
- AI sped up boilerplate and UI work a lot, but the decisions that matter still need human review: locking strategy for seats, which status codes to return, how admins are created, and the known limitations above.
- Generated code and tests can agree with each other and still be wrong, so the real-database tests and the concurrency test were the most valuable checks.

The full chat history is in [`prompts/`](prompts/).
