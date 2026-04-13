from src.core.exceptions import AppError, NotFoundError


class ChatThreadNotFoundError(NotFoundError):
    def __init__(self):
        super().__init__(detail="Chat thread not found")


class ChatStreamError(AppError):
    def __init__(self, detail: str = "Failed to stream discussion"):
        super().__init__(detail=detail, status_code=500)
