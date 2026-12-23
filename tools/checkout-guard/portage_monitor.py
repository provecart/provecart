"""Optional observation worker for a long-lived Portage host.

The caller retains native buyer approval and checkout control. Enqueueing
does not await a remote verdict. Results are telemetry, never permissions.
One-shot CLI processes need a separate long-lived worker; they must not wait
for this queue during checkout or assume that work survives process exit.
"""
from collections import OrderedDict
import hashlib
import json
import re
import time
from queue import Empty, Full, Queue
from threading import Event, Lock, Thread

from checkout_guard import check
from portage_precheck import build_subject
from preflight import check_expiry


class PortageMonitor:
    def __init__(self, transport, on_result, capacity=16):
        if type(capacity) is not int or not 1 <= capacity <= 100:
            raise ValueError("capacity must be between 1 and 100")
        self._transport = transport
        self._on_result = on_result
        self._queue = Queue(maxsize=capacity)
        self._seen = OrderedDict()
        self._lock = Lock()
        self._closed = Event()
        self._paused = None
        self._paused_until = 0.0
        self._recent_limit = 4 * capacity
        self._worker = Thread(target=self._run, daemon=True)
        self._worker.start()

    def submit(self, state, raw_checkout, mandate_id, attempt_id, *,
               native_approved, complete_one_time_direct_sale):
        """Return a local admission status without making a network request.

        The host supplies its already approved, immutable checkout snapshot
        and a stable opaque attempt ID (new ID for any corrected proposal).
        Only the minimal public verification subject is queued.
        """
        try:
            if not isinstance(attempt_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,120}", attempt_id):
                return "unsupported"
            subject = build_subject(
                state, raw_checkout, mandate_id,
                native_approved=native_approved,
                complete_one_time_direct_sale=complete_one_time_direct_sale,
            )
            digest = hashlib.sha256(json.dumps(
                subject, sort_keys=True, allow_nan=False
            ).encode()).hexdigest()
        except Exception:
            return "unsupported"
        with self._lock:
            if self._closed.is_set():
                return "closed"
            if self._paused and time.monotonic() < self._paused_until:
                return self._paused
            existing = self._seen.get(attempt_id)
            if existing:
                if existing[0] != digest:
                    return "conflicting_attempt"
                if existing[1] != "retry":
                    return "duplicate"
            try:
                self._queue.put_nowait((attempt_id, subject, raw_checkout.get("expires_at")))
            except Full:
                return "queue_full"
            self._seen[attempt_id] = (digest, "pending")
        return "queued"

    def close(self):
        """Stop accepting work; queued work may be discarded on process exit."""
        with self._lock:
            self._closed.set()
            while True:
                try:
                    attempt_id, _, _ = self._queue.get_nowait()
                except Empty:
                    break
                del self._seen[attempt_id]
                self._queue.task_done()

    def _run(self):
        while not self._closed.is_set():
            try:
                attempt_id, subject, expiry = self._queue.get(timeout=0.1)
            except Empty:
                continue
            try:
                with self._lock:
                    paused = self._paused if time.monotonic() < self._paused_until else None
                if expiry:
                    check_expiry(expiry)
                key = "monitor:" + attempt_id
                result = {"failure": paused} if paused else check("cart", subject, self._transport, key, mode="monitor")
                if result.get("failure") == "temporary_unavailable" and result.get("retry_after", 0) in (None, 0, 1, 2):
                    delay = max(0.25, result.get("retry_after") or 0)
                    if self._closed.wait(delay):
                        raise RuntimeError("observer closed")
                    if expiry:
                        check_expiry(expiry)
                    result = check("cart", subject, self._transport, key, mode="monitor")
            except Exception:
                result = {}
            observed = result.get("monitoring") is True
            with self._lock:
                if result.get("failure") == "payment_required":
                    self._paused = "payment_required"
                    self._paused_until = float("inf")
                elif result.get("failure") == "rate_limited" and not paused:
                    self._paused = "rate_limited"
                    self._paused_until = time.monotonic() + max(1, result.get("retry_after") or 60)
                digest, _ = self._seen[attempt_id]
                # Preserve the digest after failures. Only an unchanged
                # attempt can retry within the bounded local history; the
                # API also rejects reuse with a different request body.
                self._seen[attempt_id] = (digest, "observed" if observed else "retry")
                self._seen.move_to_end(attempt_id)
                completed = [key for key, entry in self._seen.items() if entry[1] != "pending"]
                for old in completed[:-self._recent_limit]:
                    del self._seen[old]
            telemetry = {"status": "observed" if observed else result.get("failure", "unavailable")}
            if observed:
                telemetry.update(verdict=result["verdict"], record_id=result["record_id"],
                                 would_allow=result["would_allow"])
            elif telemetry["status"] == "payment_required":
                telemetry["action"] = "restart_after_authorized_allowance_change"
            try:
                self._on_result(attempt_id, telemetry)
            except Exception:
                # An operator telemetry sink cannot break checkout or the worker.
                pass
            finally:
                self._queue.task_done()
