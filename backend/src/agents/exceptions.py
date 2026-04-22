from src.core.exceptions import ConflictError, NotFoundError


class AgentNotFoundError(NotFoundError):
    def __init__(self):
        super().__init__(detail="Agent not found")


class AgentAlreadyExistsError(ConflictError):
    def __init__(self):
        super().__init__(detail="Agent with this name already exists")


class InvalidAgentLLMCredentialError(NotFoundError):
    def __init__(self):
        super().__init__(detail="LLM credential not found")
