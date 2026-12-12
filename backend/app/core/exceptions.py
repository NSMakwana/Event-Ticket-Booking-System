"""Framework-independent domain exception hierarchy."""


class DomainError(Exception):
    """Base domain exception translated into structured JSON HTTP errors."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str,
        status_code: int,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


class ConflictError(DomainError):
    """Raised on uniqueness, capacity, or state conflicts (HTTP 409)."""

    def __init__(self, message: str, *, error_code: str) -> None:
        super().__init__(message, error_code=error_code, status_code=409)


class UnauthorizedError(DomainError):
    """Raised on invalid credentials or invalid/missing authentication (HTTP 401)."""

    def __init__(self, message: str, *, error_code: str) -> None:
        super().__init__(message, error_code=error_code, status_code=401)


class ForbiddenError(DomainError):
    """Raised when an authenticated user lacks required permissions (HTTP 403)."""

    def __init__(self, message: str, *, error_code: str) -> None:
        super().__init__(message, error_code=error_code, status_code=403)


class ValidationBusinessError(DomainError):
    """Raised on temporal or domain rule violations (HTTP 400)."""

    def __init__(self, message: str, *, error_code: str) -> None:
        super().__init__(message, error_code=error_code, status_code=400)


class NotFoundError(DomainError):
    """Raised when a requested resource does not exist (HTTP 404)."""

    def __init__(self, message: str, *, error_code: str) -> None:
        super().__init__(message, error_code=error_code, status_code=404)
