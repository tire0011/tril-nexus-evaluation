"""Newline-delimited JSON framing (JSON Lines) with a hard size cap.

Standard-library only. One JSON object per line on stdin/stdout of the
learner subprocess. Frames above MAX_FRAME_BYTES are a transport error,
never silently truncated.
"""

import json

MAX_FRAME_BYTES = 1 * 1024 * 1024  # 1 MiB hard cap per frame (request or response)


class FramingError(Exception):
    """Transport-level framing failure (oversize or malformed JSON)."""


def encode_frame(obj) -> bytes:
    raw = json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if len(raw) + 1 > MAX_FRAME_BYTES:
        raise FramingError("outgoing frame too large: %d bytes (cap %d)"
                           % (len(raw) + 1, MAX_FRAME_BYTES))
    return raw + b"\n"


def decode_frame(line: bytes):
    if line is None or len(line) > MAX_FRAME_BYTES:
        raise FramingError("incoming frame exceeds cap of %d bytes" % MAX_FRAME_BYTES)
    try:
        return json.loads(line.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise FramingError("malformed JSON frame: %s" % exc)
