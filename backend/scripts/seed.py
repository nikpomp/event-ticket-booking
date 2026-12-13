"""Load demo data: an admin, a regular user and a handful of upcoming events.

Run from the backend folder:  python -m scripts.seed
Safe to run twice; existing emails and event codes are skipped.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import Event, User
from app.schemas import RegisterIn
from app.services.auth_service import register_user

DEMO_PASSWORD = "password123"
USERS = [("Admin", "admin@example.com"), ("Alice Rao", "alice@example.com")]


def days(n: float, hour: int = 19) -> datetime:
    day = datetime.now(timezone.utc) + timedelta(days=n)
    return day.replace(hour=hour, minute=0, second=0, microsecond=0)


EVENTS = [
    ("NEON-001", "Neon Skies Live", "Riverside Arena", "concert", days(6), "89.00", 240),
    ("JAZZ-014", "Blue Note Sunday Jazz", "The Blue Room", "concert", days(12, 18), "35.00", 60),
    ("DEV-2027", "DevConf India 2027", "Bengaluru Expo Centre", "conference", days(25, 9), "199.00", 500),
    ("AI-SUM", "Applied AI Summit", "Taj Convention Hall", "conference", days(40, 9), "149.50", 8),
    ("DERBY-09", "City Derby: Lions vs Tigers", "Nehru Stadium", "sports", days(9, 16), "45.00", 1200),
    ("T20-FIN", "T20 Finals", "Ekana Stadium", "sports", days(30, 18), "60.00", 0),
    ("HAML-03", "Hamlet", "Royal Playhouse", "theatre", days(15, 20), "55.00", 90),
    ("MUSL-21", "Midnight in Lucknow, the musical", "Grand Theatre", "theatre", days(21, 19), "70.00", 150),
]


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        for name, email in USERS:
            if db.scalar(select(User).where(User.email == email)) is None:
                register_user(db, RegisterIn(name=name, email=email, password=DEMO_PASSWORD))
        for code, name, venue, category, starts_at, price, seats in EVENTS:
            if db.scalar(select(Event).where(Event.code == code)) is None:
                db.add(Event(code=code, name=name, venue=venue, category=category,
                             starts_at=starts_at, price=price, seats_available=seats))
        db.commit()
    print(f"Seeded. Log in as admin@example.com or alice@example.com with password '{DEMO_PASSWORD}'.")


if __name__ == "__main__":
    main()
