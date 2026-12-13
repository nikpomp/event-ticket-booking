"""Registration and authentication rules."""
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.errors import AuthenticationError, ConflictError
from app.models import User
from app.schemas import LoginIn, RegisterIn
from app.security import hash_password, verify_password

# Verifying against this when the user is unknown keeps response time similar.
_DUMMY_HASH = hash_password("not-a-real-password")


def register_user(db: Session, data: RegisterIn) -> User:
    email = data.email.lower()
    role = "admin" if email in get_settings().admin_email_set else "user"
    user = User(name=data.name.strip(), email=email, password_hash=hash_password(data.password), role=role)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError("An account with this email already exists")
    return user


def authenticate(db: Session, data: LoginIn) -> User:
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    stored_hash = user.password_hash if user else _DUMMY_HASH
    password_ok = verify_password(data.password, stored_hash)
    if not user or not password_ok:
        raise AuthenticationError("Invalid email or password")
    return user
