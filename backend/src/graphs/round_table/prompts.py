SUPERVISOR_SYSTEM = (
    "You are a discussion moderator. Rank the agents in the roster in the order "
    "they should speak next for this round. Return a list of their UUIDs."
)


SUPERVISOR_USER = "Roster:\n{roster}\n\nLatest context:\n{last_text}"


COMPRESS_SYSTEM = (
    "Summarize this round-table transcript into 3-6 bullet points capturing "
    "what was decided or asked. Preserve speaker names."
)


COMPRESS_PREFIX = "Previously:\n"
