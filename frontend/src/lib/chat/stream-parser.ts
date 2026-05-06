import type { StreamPart } from "@/lib/chat/stream-parts";

/**
 * Parse an SSE body into a sequence of Vercel AI SDK stream parts.
 *
 * Wire format (from `backend/src/chat/streaming/encoder.py`):
 *
 *   data: {"type":"text-delta","id":"txt_...","delta":"..."}\n\n
 *   :ping\n\n                     <-- heartbeat (SSE comment line)
 *   data: [DONE]\n\n               <-- stream terminator
 *
 * Yields one `StreamPart` per `data:` line whose payload parses as JSON.
 * Heartbeat lines (starting with `:`) and malformed JSON are silently
 * skipped. `[DONE]` ends iteration cleanly.
 */
export async function* parseSse(
  body: ReadableStream<Uint8Array>,
): AsyncGenerator<StreamPart, void, void> {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) {
        buffer += decoder.decode();
        yield* drainLines(buffer, true);
        return;
      }
      buffer += decoder.decode(value, { stream: true });

      let terminator = indexOfTerminator(buffer);
      while (terminator.index >= 0) {
        const rawEvent = buffer.slice(0, terminator.index);
        buffer = buffer.slice(terminator.index + terminator.length);
        const part = eventToPart(rawEvent);
        if (part === DONE) return;
        if (part !== null) yield part;
        terminator = indexOfTerminator(buffer);
      }
    }
  } finally {
    reader.releaseLock();
  }
}

const DONE = Symbol("sse-done");

function* drainLines(
  tail: string,
  endOfStream: boolean,
): Generator<StreamPart, void, void> {
  if (!endOfStream || tail.length === 0) return;
  const part = eventToPart(tail);
  if (part && part !== DONE) yield part;
}

/** SSE event boundary is a blank line: either "\n\n" or "\r\n\r\n". */
function indexOfTerminator(buffer: string): { index: number; length: number } {
  const crlf = buffer.indexOf("\r\n\r\n");
  const lf = buffer.indexOf("\n\n");
  if (crlf === -1 && lf === -1) return { index: -1, length: 0 };
  if (crlf === -1) return { index: lf, length: 2 };
  if (lf === -1) return { index: crlf, length: 4 };
  return crlf < lf
    ? { index: crlf, length: 4 }
    : { index: lf, length: 2 };
}

/** Return the first `data:` payload inside a multi-line event, a sentinel
 *  for the terminator, or null if the event is a comment / empty / malformed. */
function eventToPart(rawEvent: string): StreamPart | typeof DONE | null {
  const lines = rawEvent.split(/\r?\n/);
  for (const line of lines) {
    if (line.length === 0 || line.startsWith(":")) continue;
    if (!line.startsWith("data:")) continue;
    const payload = line.slice(5).trimStart();
    if (payload === "[DONE]") return DONE;
    try {
      return JSON.parse(payload) as StreamPart;
    } catch {
      return null;
    }
  }
  return null;
}
