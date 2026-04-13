from src.core.exceptions import NotFoundError


class UserNotFoundError(NotFoundError):
    def __init__(self):
        super().__init__(detail="User not found")
