from src.core.exceptions import ConflictError, NotFoundError


class AssistantNotFoundError(NotFoundError):
    def __init__(self):
        super().__init__(detail="Assistant not found")


class AssistantAlreadyExistsError(ConflictError):
    def __init__(self):
        super().__init__(detail="Assistant with this name already exists")


class InvalidAssistantLLMCredentialError(NotFoundError):
    def __init__(self):
        super().__init__(detail="LLM credential not found")
