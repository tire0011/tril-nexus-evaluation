"""Executable evaluator protocol client for an EXTERNAL learner subprocess.

Process boundary: the learner is always a separate OS process; this client
talks to it over newline-delimited JSON frames on stdin/stdout (standard
subprocess pipes, no new dependencies).

Guarantees implemented here (all evaluator-side, protocol mechanics only):
  * explicit schema version/profile selection; unresolved joint profiles
    fail closed (ProtocolConfigError) instead of being silently adopted;
  * request validation against the pinned Draft 2020-12 schemas BEFORE send;
  * bounded per-request timeout and bounded frame size;
  * strict correlation: response must echo protocol/version/op/request_id;
  * transport errors (timeout, oversize, malformed, echo mismatch, dead
    process) are kept strictly separate from learner outcomes
    (accepted/abstain/unsupported/error);
  * stable append-only request/event ledger (JSONL) with SHA-256 of the exact
    bytes sent; duplicate (session_id, request_id) is rejected LOCALLY before
    any bytes are written, so there is no implicit duplicate execution;
  * response schema validation (unexpected response fields are rejected).
"""

import hashlib
import json
import os
import queue
import subprocess
import threading
import time
import uuid

from . import framing, schemas as schema_mod

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROFILES_PATH = os.path.join(ROOT, "profiles.json")


class ProtocolConfigError(Exception):
    """Profile/version not selectable (fail closed)."""


class TransportError(Exception):
    """Transport-level failure only; never a cognitive outcome."""

    def __init__(self, kind, detail):
        super().__init__("%s: %s" % (kind, detail))
        self.kind = kind
        self.detail = detail


class ReplayError(Exception):
    """Duplicate (session_id, request_id) rejected locally; nothing was sent."""


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_profiles(path=PROFILES_PATH):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


class LearnerClient:
    def __init__(self, command, run_dir, profile=None, request_timeout=10.0,
                 max_frame=framing.MAX_FRAME_BYTES, on_send=None):
        """command: list, e.g. [sys.executable, fixture_learner.py, ...].
        run_dir: per-run directory holding ledger.jsonl (stable ledger)."""
        self.run_dir = run_dir
        os.makedirs(run_dir, exist_ok=True)
        self.ledger_path = os.path.join(run_dir, "ledger.jsonl")
        self.request_timeout = request_timeout
        self.max_frame = max_frame
        self.on_send = on_send  # test hook: callback(bytes) with exact sent frame

        profiles = load_profiles()
        profile = profile or profiles["active_profile"]
        spec = profiles["profiles"].get(profile)
        if spec is None:
            raise ProtocolConfigError("unknown profile: %s" % profile)
        if spec.get("status") != "SUPPORTED":
            raise ProtocolConfigError(
                "profile %r is %s - fail closed (unresolved joint decision): %s"
                % (profile, spec.get("status"), spec.get("reason", "")))
        self.profile = profile
        self.protocol = spec["protocol"]
        self.version = spec["version"]
        schemas_dir = os.path.normpath(os.path.join(ROOT, spec["schemas"]))
        self.schemas = schema_mod.SchemaSet(schemas_dir)

        self._seen = set()  # (session_id, request_id) already sent in this run
        if os.path.exists(self.ledger_path):
            with open(self.ledger_path, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if line:
                        e = json.loads(line)
                        self._seen.add((e["session_id"], e["request_id"]))

        self.proc = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE)
        self._q = queue.Queue()
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()
        self._seq = 0

    # -- internal ----------------------------------------------------------
    def _read_loop(self):
        try:
            for line in self.proc.stdout:
                self._q.put(line)
        except Exception as exc:  # pragma: no cover
            self._q.put(exc)
        finally:
            self._q.put(None)  # EOF sentinel

    def _append_ledger(self, entry):
        with open(self.ledger_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, sort_keys=True) + "\n")

    def _spawn(self, command):
        self.proc = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE)
        self._q = queue.Queue()
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

    # -- public ------------------------------------------------------------
    def restart(self, command):
        """Cold restart with a fresh learner process (same ledger/run dir)."""
        self.close()
        self._spawn(command)

    def request(self, req):
        """Validate, send, await, correlate and validate one request.

        Returns the validated response dict. Raises TransportError for any
        transport-level failure, ReplayError for a duplicate request_id
        (nothing is sent), ProtocolConfigError is not raised here.
        """
        op = req.get("op")
        errs = self.schemas.validate_request(op, req)
        if errs:
            raise TransportError("local_schema_rejection", errs[0])
        if req.get("protocol") != self.protocol or req.get("version") != self.version:
            raise TransportError("local_version_mismatch",
                                 "request version %r != profile %r" % (req.get("version"), self.version))
        key = (req.get("session_id"), req.get("request_id"))
        if key in self._seen:
            raise ReplayError("duplicate request_id %s in session %s - not sent"
                              % (key[1], key[0]))
        if self.proc.poll() is not None:
            entry = {"seq": self._seq + 1, "request_id": req.get("request_id"), "op": op,
                     "session_id": req.get("session_id"), "arm_id": req.get("arm_id"),
                     "request_sha256": sha256_hex(framing.encode_frame(req)) if _encodable(req) else None,
                     "status": "transport_error", "error_kind": "dead_process",
                     "detail": "learner process exited (rc=%s); request NOT sent" % self.proc.returncode}
            self._seq += 1
            self._append_ledger(entry)
            raise TransportError("dead_process", entry["detail"])

        frame = framing.encode_frame(req)
        if len(frame) > self.max_frame:
            raise TransportError("oversize_request", "%d bytes" % len(frame))
        self._seen.add(key)
        self._seq += 1
        entry = {
            "seq": self._seq, "request_id": req["request_id"], "op": op,
            "session_id": req["session_id"], "arm_id": req.get("arm_id"),
            "request_sha256": sha256_hex(frame),
            "sent_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        if self.on_send:
            self.on_send(frame)
        try:
            self.proc.stdin.write(frame)
            self.proc.stdin.flush()
        except (BrokenPipeError, OSError) as exc:
            entry.update(status="transport_error", error_kind="broken_pipe",
                         detail=str(exc))
            self._append_ledger(entry)
            raise TransportError("broken_pipe", str(exc))

        try:
            line = self._q.get(timeout=self.request_timeout)
        except queue.Empty:
            self.close()
            entry.update(status="transport_error", error_kind="timeout",
                         detail="no response within %.1fs; process killed" % self.request_timeout)
            self._append_ledger(entry)
            raise TransportError("timeout", entry["detail"])
        if line is None:
            entry.update(status="transport_error", error_kind="eof",
                         detail="learner closed stdout (rc=%s)" % self.proc.poll())
            self._append_ledger(entry)
            raise TransportError("eof", entry["detail"])
        if isinstance(line, Exception):
            entry.update(status="transport_error", error_kind="reader_error", detail=str(line))
            self._append_ledger(entry)
            raise TransportError("reader_error", str(line))

        try:
            resp = framing.decode_frame(line)
        except framing.FramingError as exc:
            entry.update(status="transport_error", error_kind="malformed_response",
                         detail=str(exc))
            self._append_ledger(entry)
            raise TransportError("malformed_response", str(exc))
        if not isinstance(resp, dict):
            entry.update(status="transport_error", error_kind="non_object_response")
            self._append_ledger(entry)
            raise TransportError("non_object_response", "response is not a JSON object")

        # strict correlation: echo of identity fields
        for f in ("protocol", "version", "op", "request_id"):
            if resp.get(f) != req.get(f):
                entry.update(status="transport_error", error_kind="echo_mismatch",
                             response_sha256=sha256_hex(line), detail="field %r: sent %r, got %r"
                             % (f, req.get(f), resp.get(f)))
                self._append_ledger(entry)
                raise TransportError("echo_mismatch", entry["detail"])

        # transport_error and learner error responses carry error_detail in
        # payload, which the per-op payload schema forbids; validate those
        # against the envelope only, substantive responses against the strict
        # per-op response schema.
        if resp.get("transport_status") == "transport_error" or resp.get("learner_outcome") == "error":
            rerrs = self.schemas.validate_envelope_response(resp)
        else:
            rerrs = self.schemas.validate_response(op, resp)
        if rerrs:
            entry.update(status="transport_error", error_kind="unexpected_response",
                         response_sha256=sha256_hex(line), detail=rerrs[0])
            self._append_ledger(entry)
            raise TransportError("unexpected_response", rerrs[0])

        entry.update(status="ok", transport_status=resp.get("transport_status"),
                     learner_outcome=resp.get("learner_outcome"),
                     response_sha256=sha256_hex(line))
        self._append_ledger(entry)
        return resp

    def send_raw(self, obj):
        """Test-only: write a raw frame bypassing local validation/ledger,
        return the raw response line (used to prove server-side replay
        detection and fault injection)."""
        frame = framing.encode_frame(obj)
        self.proc.stdin.write(frame)
        self.proc.stdin.flush()
        line = self._q.get(timeout=self.request_timeout)
        return line

    def close(self):
        if self.proc.poll() is None:
            try:
                self.proc.kill()
            except OSError:
                pass
        try:
            self.proc.wait(timeout=5)
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def new_request_id():
    return str(uuid.uuid4())


def _encodable(req):
    try:
        framing.encode_frame(req)
        return True
    except framing.FramingError:
        return False
