"""Tool registry exposed to agents.

Agents declare ``tools: list[str]`` (JSON on the Agent row). ``resolve_tools``
translates names to actual LangChain ``BaseTool`` instances. Memory tools are
appended separately by the agent factory when ``settings.memory_enabled`` is
True (see ``src/memory/tools.py:build_memory_tools``).
"""

from __future__ import annotations

from collections.abc import Callable

from langchain_core.tools import BaseTool

# Built-in tools registered by name. Keep this list small on purpose —
# extend via explicit registrations, not by auto-loading modules.
TOOL_REGISTRY: dict[str, Callable[[], BaseTool]] = {}


def register_tool(name: str, builder: Callable[[], BaseTool]) -> None:
    if name in TOOL_REGISTRY:
        raise ValueError(f"Tool already registered: {name}")
    TOOL_REGISTRY[name] = builder


def resolve_tools(names: list[str]) -> list[BaseTool]:
    """Instantiate tools for an agent from the agent's ``tools`` column.

    Unknown names are silently ignored (agents created with tools that were
    later removed must still compile).
    """
    out: list[BaseTool] = []
    for name in names:
        builder = TOOL_REGISTRY.get(name)
        if builder is not None:
            out.append(builder())
    return out
