"""Evaluator-side R1R1-candidate protocol client for an EXTERNAL learner
subprocess (newline-delimited JSON frames on stdin/stdout).

Reuses the Phase 16 framing module unchanged (standard-library JSON Lines,
hard frame cap). Implements, against the pinned upstream R1R1 schemas:

  * explicit versioned candidate profile selection from ../profiles.json;
    unresolved/foreign profiles fail closed (ProtocolConfigError) - no
    silent semantic conversion from the older 0.1-draft profile;
  * request validation against the pinned Draft 2020-12 R1R1 envelope
    BEFORE send;
  * bounded per-request timeout and bounded frame size;
  * strict correlation: response must echo protocol/version/schema_version/
    op/request_id/event_id AND the full identity tuple (experiment_id,
    learner_id, run_id, session_id, arm_id, seed) AND architecture_baseline;
  * separate request/event ID namespaces with PROVISIONAL (unapproved)
    retry semantics: identical (session, request_id) retries are rejected
    locally before any bytes are written (never reexecuted); a retry with a
    NEW request_id but the SAME event_id is allowed only if the payload
    hash is identical (the endpoint must answer with the cached response -
    verified via response_id); a conflicting duplicate (same event_id,
    different payload hash) fails closed locally, nothing sent;
  * transport failures (timeout, oversize, malformed, echo mismatch, dead
    process) stay strictly separate from learner/protocol outcomes;
  * stable append-only request/event ledger (JSONL) with SHA-256 of the
    exact bytes sent;
  * response validation against the pinned R1R1 response envelope.

Scope: protocol mechanics + provisional lifecycle conformance only. No
native TRIL code, no cognition, no answer generation.
"""

import hashlib
import json
import os
import queue
import subprocess
import sys
import threading
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PHASE16_ROOT = os.path.normpath(os.path.join(ROOT, "..", "phase16", "PHASE16-EVALUATOR-PROTOCOL-R1"))
if PHASE16_ROOT not in sys.path:
    sys.path.insert(0, PHASE16_ROOT)

from evalproto import framing  # noqa: E402  (Phase 16 module, reused unchanged)
from . import schemas as schema_mod  # noqa: E402
from . import lifecycle  # noqa: E402

PROFILES_PATH = os.path.join(ROOT, "profiles.json")


class ProtocolConfigError(Exception):
    """Profile/version not selectable (fail closed)."""


class TransportError(Exception):
    """Transport-level failure only; never a learner/protocol outcome."""

    def __init__(self, kind, detail):
        super().__init__("%s: %s" % (kind, detail))
        self.kind = kind
        self.detail = detail


class ReplayError(Exception):
    """Duplicate (session_id, request_id): rejected locally, nothing sent."""


class ConflictingEventError(Exception):
    """Same event_id with a conflicting payload hash: fail closed, nothing sent."""


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_profiles(path=PROFILES_PATH):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def new_request_id():
    return str(uuid.uuid4())


def new_event_id():
    return "evt-" + uuid.uuid4().hex


class R1R1Client:
    def __init__(self, command, run_dir, profile=None, request_timeout=10.0,
                 max_frame=framing.MAX_FRAME_BYTES, on_send=None):
        self.run_dir = run_dir
        os.makedirs(run_dir, exist_ok=True)
        self.ledger_path = os.path.join(run_dir, "ledger.jsonl")
        self.request_timeout = request_timeout
        self.max_frame = max_frame
        self.on_send = on_send

        profiles = load_profiles()
        profile = profile or profiles["active_profile"]
        spec = profiles["profiles"].get(profile)
        if spec is None:
            raise ProtocolConfigError("unknown profile: %s" % profile)
        if spec.get("status") not in ("CANDIDATE_PENDING_JOINT_APPROVAL", "SUPPORTED_PRESERVED"):
            raise ProtocolConfigError(
                "profile %r is %s - fail closed (unresolved joint decision): %s"
                % (profile, spec.get("status"), spec.get("reason", "")))
        self.profile = profile
        self.profile_status = spec["status"]
        self.protocol = spec["protocol"]
        self.version = spec["version"]
        self.schema_version = spec.get("schema_version")
        self.pinned_upstream_commit = spec.get("pinned_upstream_commit")
        schemas_dir = os.path.normpath(os.path.join(ROOT, spec["schemas"]))
        if profile.endswith("r1r1-candidate"):
            self.schemas = schema_mod.R1R1SchemaSet(schemas_dir)
        else:
            raise ProtocolConfigError(
                "profile %r is preserved for regression only; use the Phase 16 "
                "client for 0.1-draft traffic (no silent conversion)" % profile)

        self._seen_requests = set()   # (session_id, request_id)
        self._seen_events = {}        # (session_id, event_id) -> payload sha256
        if os.path.exists(self.ledger_path):
            with open(self.ledger_path, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    e = json.loads(line)
                    self._seen_requests.add((e["session_id"], e["request_id"]))
                    if e.get("event_id"):
                        self._seen_events[(e["session_id"], e["event_id"])] = e.get("payload_sha256")

        self.proc = None
        self._q = None
        self._spawn(command)
        self._seq = 0

    # -- internal ----------------------------------------------------------
    def _spawn(self, command):
        self.proc = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE)
        self._q = queue.Queue()
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

    def _read_loop(self):
        try:
            for line in self.proc.stdout:
                self._q.put(line)
        except Exception as exc:  # pragma: no cover
            self._q.put(exc)
        finally:
            self._q.put(None)

    def _append_ledger(self, entry):
        with open(self.ledger_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, sort_keys=True) + "\n")

    # -- public ------------------------------------------------------------
    def restart(self, command):
        """Cold restart: brand-new learner OS process, same ledger/run dir."""
        self.close()
        self._spawn(command)

    def request(self, req):
        """Validate, send, await, correlate and validate one R1R1 request.

        Returns the validated response dict. Raises TransportError for
        transport-level failures, ReplayError for a duplicate request_id,
        ConflictingEventError for a conflicting event duplicate (both
        raised before anything is sent).
        """
        errs = self.schemas.validate_request(req)
        if errs:
            raise TransportError("local_schema_rejection", errs[0])
        if req.get("protocol") != self.protocol or req.get("version") != self.version:
            raise TransportError("local_version_mismatch",
                                 "request version %r != profile %r" % (req.get("version"), self.version))
        if self.schema_version and req.get("schema_version") != self.schema_version:
            raise TransportError("local_version_mismatch",
                                 "schema_version %r != profile %r" % (req.get("schema_version"), self.schema_version))

        sid = req.get("session_id")
        rid = req.get("request_id")
        eid = req.get("event_id")
        payload_hash = sha256_hex(lifecycle.canonical(req.get("payload")).encode("utf-8"))

        rkey = (sid, rid)
        if rkey in self._seen_requests:
            raise ReplayError("duplicate request_id %s in session %s - not sent (identical retry never reexecutes)"
                              % (rid, sid))
        ekey = (sid, eid)
        if ekey in self._seen_events:
            if self._seen_events[ekey] != payload_hash:
                raise ConflictingEventError(
                    "conflicting duplicate event_id %s in session %s (payload hash differs) - fail closed, not sent"
                    % (eid, sid))
            # else: legitimate event retry with a new request_id; the
            # endpoint must answer with the cached response (same
            # response_id) without reexecuting - verified by the caller via
            # the response correlation + ledger.

        if self.proc.poll() is not None:
            entry = {"seq": self._seq + 1, "request_id": rid, "event_id": eid, "op": req.get("op"),
                     "session_id": sid, "request_sha256": None, "payload_sha256": payload_hash,
                     "status": "transport_error", "error_kind": "dead_process",
                     "detail": "learner process exited (rc=%s); request NOT sent" % self.proc.returncode}
            self._seq += 1
            self._append_ledger(entry)
            raise TransportError("dead_process", entry["detail"])

        frame = framing.encode_frame(req)
        if len(frame) > self.max_frame:
            raise TransportError("oversize_request", "%d bytes" % len(frame))
        self._seen_requests.add(rkey)
        self._seen_events[ekey] = payload_hash
        self._seq += 1
        entry = {
            "seq": self._seq, "request_id": rid, "event_id": eid, "op": req.get("op"),
            "session_id": sid, "arm_id": req.get("arm_id"), "learner_id": req.get("learner_id"),
            "payload_sha256": payload_hash, "request_sha256": sha256_hex(frame),
            "sent_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        if self.on_send:
            self.on_send(frame)
        try:
            self.proc.stdin.write(frame)
            self.proc.stdin.flush()
        except (BrokenPipeError, OSError) as exc:
            entry.update(status="transport_error", error_kind="broken_pipe", detail=str(exc))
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
            entry.update(status="transport_error", error_kind="malformed_response", detail=str(exc))
            self._append_ledger(entry)
            raise TransportError("malformed_response", str(exc))
        if not isinstance(resp, dict):
            entry.update(status="transport_error", error_kind="non_object_response")
            self._append_ledger(entry)
            raise TransportError("non_object_response", "response is not a JSON object")

        try:
            lifecycle.check_response_correlation(req, resp)
        except lifecycle.LifecycleViolation as exc:
            entry.update(status="transport_error", error_kind="echo_mismatch",
                         response_sha256=sha256_hex(line), detail=str(exc))
            self._append_ledger(entry)
            raise TransportError("echo_mismatch", str(exc))

        rerrs = self.schemas.validate_response(resp)
        if rerrs:
            entry.update(status="transport_error", error_kind="unexpected_response",
                         response_sha256=sha256_hex(line), detail=rerrs[0])
            self._append_ledger(entry)
            raise TransportError("unexpected_response", rerrs[0])

        entry.update(status="ok", transport_status=resp.get("transport_status"),
                     protocol_status=resp.get("protocol_status"),
                     learner_outcome=resp.get("learner_outcome"),
                     cognitive_status=(resp.get("cognitive_outcome") or {}).get("status"),
                     response_id=resp.get("response_id"), response_sha256=sha256_hex(line))
        self._append_ledger(entry)
        return resp

    def send_raw(self, obj):
        """Test-only: write a raw frame bypassing local validation/ledger."""
        frame = framing.encode_frame(obj)
        self.proc.stdin.write(frame)
        self.proc.stdin.flush()
        return self._q.get(timeout=self.request_timeout)

    def close(self):
        if self.proc is not None and self.proc.poll() is None:
            try:
                self.proc.kill()
            except OSError:
                pass
        if self.proc is not None:
            try:
                self.proc.wait(timeout=5)
            except Exception:
                pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()
