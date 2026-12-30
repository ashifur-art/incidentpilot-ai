class AuthError(Exception):
    """Base exception for authentication and authorization errors."""


class InvalidCredentialsError(AuthError):
    def __init__(self, message: str = "Invalid email or password.") -> None:
        super().__init__(message)


class InactiveUserError(AuthError):
    def __init__(self, message: str = "User account is inactive.") -> None:
        super().__init__(message)


class DuplicateEmailError(AuthError):
    def __init__(self, email: str) -> None:
        super().__init__(f"User with email '{email}' already exists.")


class InsufficientPermissionError(AuthError):
    def __init__(self, message: str = "Insufficient permissions for this action.") -> None:
        super().__init__(message)
