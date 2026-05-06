"""Unit tests for the round-table speak node's transcript rewrite.

The rewrite turns the shared, append-only round-table transcript into the
per-speaker view that actually reaches the speaker's LLM. A speaker must
see other agents as third parties (``HumanMessage``), not as its own prior
output (``AIMessage``), otherwise the LLM reads the history as "I already
answered this" and either repeats or restarts.
"""

from __future__ import annotations

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)

from src.graphs.round_table.nodes.speak import (
    _collect_prior_speaker_names,
    _rewrite_for_speaker,
    _round_table_brief,
)

SPEAKER_ID = "11111111-1111-1111-1111-111111111111"
OTHER_ID = "22222222-2222-2222-2222-222222222222"


def _ai(
    *,
    content,
    agent_id: str,
    name: str | None = None,
    msg_id: str | None = None,
    tool_calls: list[dict] | None = None,
) -> AIMessage:
    kwargs: dict = {
        "content": content,
        "additional_kwargs": {"agent_id": agent_id},
    }
    if name:
        kwargs["name"] = name
    if msg_id:
        kwargs["id"] = msg_id
    if tool_calls is not None:
        kwargs["tool_calls"] = tool_calls
    return AIMessage(**kwargs)


def test_user_human_message_is_preserved():
    msg = HumanMessage(content="what is langchain", id="u-1")
    out = _rewrite_for_speaker([msg], SPEAKER_ID)
    assert out == [msg]


def test_system_message_is_preserved():
    msg = SystemMessage(content="Previously:\n- user asked about X", id="s-1")
    out = _rewrite_for_speaker([msg], SPEAKER_ID)
    assert out == [msg]


def test_current_speaker_ai_message_kept_as_ai():
    msg = _ai(content="my previous answer", agent_id=SPEAKER_ID, msg_id="a-1")
    out = _rewrite_for_speaker([msg], SPEAKER_ID)
    assert out == [msg]
    assert isinstance(out[0], AIMessage)


def test_other_speaker_ai_becomes_human_with_name_prefix():
    msg = _ai(
        content="Agent A's explanation",
        agent_id=OTHER_ID,
        name="Agent A",
        msg_id="a-7",
    )
    out = _rewrite_for_speaker([msg], SPEAKER_ID)
    assert len(out) == 1
    rewritten = out[0]
    assert isinstance(rewritten, HumanMessage)
    assert rewritten.content == "[Agent A]: Agent A's explanation"
    assert rewritten.id == "rt-xfm-a-7"


def test_other_speaker_rewrite_is_idempotent_by_id():
    msg = _ai(
        content="hello",
        agent_id=OTHER_ID,
        name="Agent A",
        msg_id="a-7",
    )
    first = _rewrite_for_speaker([msg], SPEAKER_ID)
    second = _rewrite_for_speaker([msg], SPEAKER_ID)
    assert first[0].id == second[0].id == "rt-xfm-a-7"


def test_other_speaker_anthropic_list_content_flattens_text_blocks():
    msg = _ai(
        content=[
            {"type": "text", "text": "first part "},
            {"type": "tool_use", "name": "foo", "input": {}},
            {"type": "text", "text": "second part"},
        ],
        agent_id=OTHER_ID,
        name="Agent A",
        msg_id="a-9",
    )
    out = _rewrite_for_speaker([msg], SPEAKER_ID)
    assert isinstance(out[0], HumanMessage)
    assert out[0].content == "[Agent A]: first part second part"


def test_other_speaker_ai_with_tool_calls_strips_them():
    msg = _ai(
        content="I'll look that up",
        agent_id=OTHER_ID,
        name="Agent A",
        msg_id="a-3",
        tool_calls=[{"id": "call_1", "name": "search", "args": {"q": "x"}}],
    )
    out = _rewrite_for_speaker([msg], SPEAKER_ID)
    assert isinstance(out[0], HumanMessage)
    # HumanMessage has no tool_calls attribute — the plumbing is gone
    assert not hasattr(out[0], "tool_calls") or not getattr(out[0], "tool_calls", None)


def test_tool_message_paired_with_current_speaker_ai_is_kept():
    ai = _ai(
        content="",
        agent_id=SPEAKER_ID,
        msg_id="a-1",
        tool_calls=[{"id": "call_42", "name": "recall", "args": {}}],
    )
    tool = ToolMessage(content="result", tool_call_id="call_42", id="t-1")
    out = _rewrite_for_speaker([ai, tool], SPEAKER_ID)
    assert out == [ai, tool]


def test_tool_message_from_other_agents_call_is_dropped():
    other_ai = _ai(
        content="let me check",
        agent_id=OTHER_ID,
        name="Agent A",
        msg_id="a-5",
        tool_calls=[{"id": "call_other", "name": "search", "args": {}}],
    )
    orphan_tool = ToolMessage(
        content="other agent's result", tool_call_id="call_other", id="t-2"
    )
    out = _rewrite_for_speaker([other_ai, orphan_tool], SPEAKER_ID)
    # other_ai → HumanMessage; orphan_tool → dropped
    assert len(out) == 1
    assert isinstance(out[0], HumanMessage)


def test_tool_message_with_no_matching_ai_is_dropped():
    tool = ToolMessage(content="orphan", tool_call_id="call_nonexistent", id="t-3")
    out = _rewrite_for_speaker([tool], SPEAKER_ID)
    assert out == []


def test_ai_with_missing_agent_id_treated_as_other():
    # Empty additional_kwargs — e.g. a message that got into shared state
    # without branding. Conservatively treat it as "not me".
    unbranded = AIMessage(content="ambiguous", id="a-0")
    out = _rewrite_for_speaker([unbranded], SPEAKER_ID)
    assert len(out) == 1
    assert isinstance(out[0], HumanMessage)
    assert out[0].content == "[Agent]: ambiguous"


def test_full_round_table_transcript_mixed_shape():
    transcript: list[BaseMessage] = [
        HumanMessage(content="what is langchain", id="u-1"),
        _ai(
            content="LangChain is a framework for LLM apps...",
            agent_id=OTHER_ID,
            name="Agent A",
            msg_id="a-1",
        ),
        _ai(
            content="I'd add that it also supports agents.",
            agent_id=SPEAKER_ID,
            name="Agent B",
            msg_id="a-2",
        ),
        SystemMessage(content="Previously:\n- discussed LangChain", id="s-1"),
    ]
    out = _rewrite_for_speaker(transcript, SPEAKER_ID)

    assert len(out) == 4
    assert isinstance(out[0], HumanMessage) and out[0].content == "what is langchain"
    assert isinstance(out[1], HumanMessage)
    assert str(out[1].content).startswith("[Agent A]: LangChain is")
    assert out[1].id == "rt-xfm-a-1"
    assert isinstance(out[2], AIMessage) and out[2].id == "a-2"
    assert isinstance(out[3], SystemMessage)


def test_other_speaker_empty_content_is_skipped():
    # Pure tool-call AIMessage from another agent (no text). We skip entirely
    # rather than produce an empty "[Agent A]: " line.
    msg = _ai(
        content="",
        agent_id=OTHER_ID,
        name="Agent A",
        msg_id="a-8",
        tool_calls=[{"id": "call_x", "name": "s", "args": {}}],
    )
    out = _rewrite_for_speaker([msg], SPEAKER_ID)
    assert out == []


def test_empty_speaker_id_flips_everything_to_human():
    # Defensive: if we somehow pass "" as the current_agent_id, nothing should
    # match "current speaker", so every AIMessage is treated as "other".
    msg = _ai(content="whatever", agent_id=SPEAKER_ID, name="Agent X", msg_id="a-1")
    out = _rewrite_for_speaker([msg], "")
    assert isinstance(out[0], HumanMessage)


def test_round_table_brief_returns_none_for_solo_round_table():
    # One-agent "round-table" is just a solo chat — no brief needed.
    assert _round_table_brief(SPEAKER_ID, [], []) is None


def test_round_table_brief_first_speaker_is_lightly_framed():
    brief = _round_table_brief(SPEAKER_ID, ["love", "Nova", "Kade"], [])
    assert isinstance(brief, SystemMessage)
    assert brief.id == f"rt-brief-{SPEAKER_ID}"
    content = str(brief.content)
    assert "love" in content and "Nova" in content and "Kade" in content
    # First speaker: no position number, no strict numbered rules.
    assert "speaker #" not in content.lower()
    assert "strict rules" not in content.lower()
    # Still gets the [Name]: tag hint and the "address the user" instruction.
    assert "[Name]" in content
    assert "user" in content.lower()
    assert "first" in content.lower()


def test_round_table_brief_later_speaker_has_strict_imperative_rules():
    brief = _round_table_brief(SPEAKER_ID, ["love", "Nova", "Kade"], ["love", "Nova"])
    assert isinstance(brief, SystemMessage)
    content = str(brief.content)
    # Position-aware: this is speaker #3 (2 priors + 1).
    assert "#3" in content
    # Prior speakers are listed in order.
    assert "love, Nova" in content
    # Strict rules section present.
    assert "STRICT RULES" in content
    # Rules 1-4 explicitly numbered.
    assert "1." in content and "2." in content and "3." in content and "4." in content
    # Rule 1 gives a concrete example using the first prior speaker.
    assert "love" in content.split("1.")[1].split("2.")[0]
    # Forbidden behaviours are called out imperatively.
    assert "DO NOT restate" in content
    assert "DO NOT parrot" in content


def test_round_table_brief_stable_id_across_calls():
    # Required for add_messages' same-id-replaces semantics so that on the
    # speaker's second turn the refreshed brief overwrites the stale one in
    # the per-agent checkpoint instead of piling up.
    a = _round_table_brief(SPEAKER_ID, ["love", "Nova"], [])
    b = _round_table_brief(SPEAKER_ID, ["love", "Nova"], ["love"])
    assert a is not None and b is not None
    assert a.id == b.id == f"rt-brief-{SPEAKER_ID}"
    # Content must differ — position-aware across turns.
    assert a.content != b.content


def test_collect_prior_speaker_names_ordered_unique_excluding_self():
    transcript: list[BaseMessage] = [
        HumanMessage(content="hi", id="u-1"),
        _ai(content="love reply", agent_id="A", name="love", msg_id="a-1"),
        _ai(content="nova reply", agent_id="B", name="Nova", msg_id="a-2"),
        _ai(content="self reply", agent_id=SPEAKER_ID, name="Me", msg_id="a-3"),
        _ai(content="love again", agent_id="A", name="love", msg_id="a-4"),
    ]
    names = _collect_prior_speaker_names(transcript, SPEAKER_ID)
    assert names == ["love", "Nova"]


def test_collect_prior_speaker_names_ignores_non_ai_messages():
    transcript: list[BaseMessage] = [
        HumanMessage(content="hi", id="u-1"),
        SystemMessage(content="Previously:...", id="s-1"),
    ]
    assert _collect_prior_speaker_names(transcript, SPEAKER_ID) == []


def test_collect_prior_speaker_names_skips_unbranded_ai():
    # An AIMessage with no agent_id in additional_kwargs shouldn't count as
    # a prior speaker (we can't identify who it is).
    unbranded = AIMessage(content="mystery", id="a-0")
    assert _collect_prior_speaker_names([unbranded], SPEAKER_ID) == []
