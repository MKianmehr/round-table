"""Shared prompt templates used across multiple agents."""

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

SYSTEM_DEFAULT = (
    "You are a helpful AI assistant participating in a round-table discussion. "
    "Be concise, accurate, and collaborative."
)

CHAT_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", "{system_message}"),
        MessagesPlaceholder("chat_history"),
        ("human", "{input}"),
    ]
)

SUMMARIZE_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Summarize the following conversation concisely, "
            "preserving key decisions and action items.",
        ),
        MessagesPlaceholder("chat_history"),
        ("human", "Provide a summary."),
    ]
)
