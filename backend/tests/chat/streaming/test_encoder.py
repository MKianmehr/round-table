"""Byte-exact SSE encoding for the Vercel AI SDK UI Message Stream v1."""

from __future__ import annotations

from src.chat.streaming.encoder import (
    encode_done,
    encode_heartbeat,
    encode_part,
    sse_headers,
)
from src.chat.streaming.protocol import (
    DataPart,
    FinishPart,
    StartPart,
    TextDeltaPart,
    TextEndPart,
    TextStartPart,
)


def test_text_delta_serializes_only_set_fields():
    out = encode_part(TextDeltaPart(id="txt_abc", delta="hi"))
    assert out == b'data: {"type":"text-delta","id":"txt_abc","delta":"hi"}\n\n'


def test_start_with_message_id():
    out = encode_part(StartPart(messageId="msg_xyz"))
    assert out == b'data: {"type":"start","messageId":"msg_xyz"}\n\n'


def test_finish_defaults_drop_none_fields():
    # FinishPart has optional finishReason + messageMetadata; with neither set,
    # exclude_none should keep the wire output minimal.
    out = encode_part(FinishPart())
    assert out == b'data: {"type":"finish"}\n\n'


def test_data_part_transient_serialization():
    part = DataPart(
        type="data-agent-typing",
        id="txt_abc",
        data={"agent_id": "11111111-1111-1111-1111-111111111111"},
        transient=True,
    )
    out = encode_part(part)
    assert (
        out
        == b'data: {"type":"data-agent-typing","data":{"agent_id":"11111111-1111-1111-1111-111111111111"},"id":"txt_abc","transient":true}\n\n'
    )


def test_done_marker_is_canonical():
    assert encode_done() == b"data: [DONE]\n\n"


def test_heartbeat_is_sse_comment():
    # Comment frames are ignored by EventSource / useChat but defeat proxy idle timeouts.
    assert encode_heartbeat() == b":ping\n\n"


def test_required_response_headers():
    h = sse_headers()
    assert h["x-vercel-ai-ui-message-stream"] == "v1"
    assert h["Content-Type"].startswith("text/event-stream")
    assert h["Cache-Control"] == "no-cache"
    assert h["X-Accel-Buffering"] == "no"


def test_full_step_byte_sequence():
    """Realistic step: start → start-step → text-start → text-delta → text-end → finish."""
    parts = [
        StartPart(messageId="msg_1"),
        TextStartPart(id="txt_1"),
        TextDeltaPart(id="txt_1", delta="hi"),
        TextEndPart(id="txt_1"),
        FinishPart(),
    ]
    framed = b"".join(encode_part(p) for p in parts) + encode_done()
    expected = (
        b'data: {"type":"start","messageId":"msg_1"}\n\n'
        b'data: {"type":"text-start","id":"txt_1"}\n\n'
        b'data: {"type":"text-delta","id":"txt_1","delta":"hi"}\n\n'
        b'data: {"type":"text-end","id":"txt_1"}\n\n'
        b'data: {"type":"finish"}\n\n'
        b"data: [DONE]\n\n"
    )
    assert framed == expected
