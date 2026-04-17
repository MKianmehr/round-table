from src.core.exceptions import AppError, ConflictError, NotFoundError


class LLMError(AppError):
    """Base exception for LLM-related errors."""

    def __init__(self, detail: str = "LLM error"):
        super().__init__(detail=detail, status_code=502)


class LLMProviderNotConfiguredError(LLMError):
    def __init__(self, detail: str = "LLM provider is not configured"):
        super().__init__(detail=detail)


class LLMRateLimitedError(LLMError):
    def __init__(self, detail: str = "LLM rate limit exceeded, please retry later"):
        super().__init__(detail=detail)


class LLMTokenLimitExceededError(LLMError):
    def __init__(self, detail: str = "Input exceeds the model's token limit"):
        super().__init__(detail=detail)


class LLMCredentialNotFoundError(NotFoundError):
    def __init__(self):
        super().__init__(detail="LLM credential not found")


class LLMCredentialAlreadyExistsError(ConflictError):
    def __init__(self):
        super().__init__(detail="LLM credential with this name already exists")


class LLMCredentialInUseError(ConflictError):
    def __init__(self):
        super().__init__(detail="LLM credential is in use by one or more assistants")
