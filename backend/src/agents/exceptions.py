from src.core.exceptions import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)


class AgentNotFoundError(NotFoundError):
    def __init__(self):
        super().__init__(detail="Agent not found")


class AgentAlreadyExistsError(ConflictError):
    def __init__(self):
        super().__init__(detail="Agent with this name already exists")


class InvalidAgentLLMCredentialError(NotFoundError):
    def __init__(self):
        super().__init__(detail="LLM credential not found")


class UnknownAgentIdsError(BadRequestError):
    def __init__(self, ids: list[str]):
        super().__init__(detail=f"Unknown agent ids: {sorted(ids)}")


class AgentInactiveError(BadRequestError):
    def __init__(self, name: str):
        super().__init__(detail=f"Agent {name!r} is inactive")


class AgentAccessDeniedError(ForbiddenError):
    def __init__(self, name: str):
        super().__init__(detail=f"Agent {name!r} is private")
