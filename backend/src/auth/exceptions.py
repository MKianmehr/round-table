from src.core.exceptions import ConflictError, UnauthorizedError


class InvalidCredentialsError(UnauthorizedError):
    def __init__(self):
        super().__init__(detail="Invalid email or password")


class TokenExpiredError(UnauthorizedError):
    def __init__(self):
        super().__init__(detail="Token has expired")


class InvalidTokenError(UnauthorizedError):
    def __init__(self):
        super().__init__(detail="Invalid token")


class EmailAlreadyExistsError(ConflictError):
    def __init__(self):
        super().__init__(detail="A user with this email already exists")
