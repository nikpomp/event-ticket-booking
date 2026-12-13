"""Domain exceptions. The API layer maps each one to an HTTP status in one place."""


class DomainError(Exception):
    """Base class for expected, user-facing business errors."""

    status_code = 400

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class ConflictError(DomainError):
    status_code = 409


class NotFoundError(DomainError):
    status_code = 404


class ForbiddenError(DomainError):
    status_code = 403


class AuthenticationError(DomainError):
    status_code = 401


class ValidationFailure(DomainError):
    """Business-rule violation (e.g. too many tickets). Reported as 422."""

    status_code = 422
