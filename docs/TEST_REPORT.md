# Test report

Generated on 2026-12-13 from real runs of both suites against a real PostgreSQL 16 database (no in-memory database).

| Suite | Command | Result |
|---|---|---|
| Backend (pytest) | `cd backend && pytest --cov=app` | 64 passed, 99% line coverage |
| Frontend (Vitest) | `cd frontend && npm test` | 11 passed |

## Backend

```text
collected 64 items
tests/test_auth.py ............                                          [ 18%]
tests/test_bookings.py ...................                               [ 48%]
tests/test_events.py .....................                               [ 81%]
tests/test_health.py .                                                   [ 82%]
tests/test_search.py ...........                                         [100%]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.13.18-final-0 _______________
Name                              Stmts   Miss  Cover   Missing
---------------------------------------------------------------
app/__init__.py                       0      0   100%
app/config.py                        19      0   100%
app/database.py                      12      0   100%
app/deps.py                          24      0   100%
app/errors.py                        15      0   100%
app/main.py                          25      0   100%
app/models.py                        50      0   100%
app/routers/__init__.py               0      0   100%
app/routers/auth.py                  19      0   100%
app/routers/bookings.py              14      0   100%
app/routers/events.py                34      0   100%
app/schemas.py                      118      2    98%   56, 169
app/security.py                      17      0   100%
app/services/__init__.py              0      0   100%
app/services/auth_service.py         27      0   100%
app/services/booking_service.py      37      0   100%
app/services/event_service.py        76      3    96%   66-68
---------------------------------------------------------------
TOTAL                               487      5    99%
======================== 64 passed, 1 warning in 26.29s ========================
```

Uncovered lines are the defensive duplicate-code race handler in `event_service._commit` (only reachable when two writers collide at the database) and two validator pass-through branches in `schemas.py`.

Business rules covered by tests: unique event code (create and update), ticket count must be a whole number >= 1 and <= seats available (seats unchanged on rejection), no booking of started events, booking record fields and snapshot total price, owner-only cancellation before the event starts, no double cancellation, seats returned on cancel, and a 10-thread concurrency test proving seats are never oversold.

## Frontend

```text
 RUN  v5.1.2 /home/claude/event-ticket-booking/frontend
 ✓ src/test/ui.test.jsx > unavailableReason > allows booking an upcoming event with seats 2ms
 ✓ src/test/ui.test.jsx > unavailableReason > flags sold out events 1ms
 ✓ src/test/ui.test.jsx > unavailableReason > flags events that have started, even if seats remain 0ms
 ✓ src/test/ui.test.jsx > BookDialog > books the chosen number of tickets and shows the running total 152ms
 ✓ src/test/ui.test.jsx > BookDialog > blocks more tickets than seats left 25ms
 ✓ src/test/ui.test.jsx > BookDialog > blocks zero tickets 24ms
 ✓ src/test/ui.test.jsx > BookDialog > shows the server's error and lets the user retry 22ms
 ✓ src/test/ui.test.jsx > helpers > formats FastAPI validation errors into one readable line 1ms
 ✓ src/test/ui.test.jsx > helpers > knows when an event has started 0ms
 ✓ src/test/ui.test.jsx > helpers > round-trips local datetime input through UTC ISO 1ms
 ✓ src/test/ui.test.jsx > helpers > converts search dates to UTC and leaves blanks empty 0ms
 Test Files  1 passed (1)
      Tests  11 passed (11)
   Start at  18:24:48
   Duration  949ms (environment 51%, tests 28%, setup 9%, import 8%, transform 3%, worker 1%)
```
