"""Local, observation-only Ruby/Python IPC. Start outside the checkout path."""
import argparse
from collections import Counter
import errno
import fcntl
import json
import os
from pathlib import Path
import socket
import stat
import time
from threading import Lock

from checkout_guard import api_transport
from portage_monitor import PortageMonitor

MAX_PACKET = 32768
MONITOR_VERSION = "1.1.0"
PACKET_FIELDS = {"version", "state", "checkout", "mandate_id", "attempt_id",
                 "native_approved", "complete_one_time_direct_sale"}


def private_directory(path):
    parent = path.parent
    info = parent.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("use a socket directory owned by you with mode 0700")


def read_key(path):
    private_directory(path)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "r") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("use an owner-only regular key file")
        key = handle.read(513).strip()
    if not key or len(key) > 512 or any(char.isspace() for char in key):
        raise ValueError("invalid key file")
    return key


def receive(connection):
    """One complete newline-terminated frame with a fixed deadline and limit."""
    deadline = time.monotonic() + 0.2
    frame = bytearray()
    while len(frame) <= MAX_PACKET:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return None
        connection.settimeout(remaining)
        chunk = connection.recv(min(4096, MAX_PACKET + 1 - len(frame)))
        if not chunk:
            break
        frame.extend(chunk)
        if b"\n" in frame:
            break
    if len(frame) > MAX_PACKET or not frame.endswith(b"\n") or frame.count(b"\n") != 1:
        return None
    def unique_fields(pairs):
        values = dict(pairs)
        if len(values) != len(pairs):
            raise ValueError("duplicate field")
        return values
    def invalid_constant(_):
        raise ValueError("invalid JSON constant")
    return json.loads(frame, object_pairs_hook=unique_fields, parse_constant=invalid_constant)


def handle(connection, observer):
    try:
        packet = receive(connection)
        if not isinstance(packet, dict) or set(packet) != PACKET_FIELDS or type(packet["version"]) is not int or packet["version"] != 1:
            return "unsupported"
        if has_unsupported_fields(packet["state"]) or has_unsupported_fields(packet["checkout"]):
            return "unsupported_fields"
        return observer.submit(
            packet["state"], packet["checkout"], packet["mandate_id"], packet["attempt_id"],
            native_approved=packet["native_approved"],
            complete_one_time_direct_sale=packet["complete_one_time_direct_sale"],
        )
    except (OSError, ValueError, TypeError, RecursionError):
        return "unsupported"


def has_unsupported_fields(value):
    if isinstance(value, dict):
        return "__unsupported_field__" in value or any(map(has_unsupported_fields, value.values()))
    if isinstance(value, list):
        return any(map(has_unsupported_fields, value))
    return False


def serve(path, observer, stop, ready=None, on_status=None):
    path = Path(path).absolute()
    private_directory(path)
    lock_path = path.with_name(path.name + ".lock")
    with os.fdopen(os.open(lock_path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600), "r+") as lock:
        info = os.fstat(lock.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("invalid socket lock")
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        if path.exists():
            info = path.lstat()
            if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.getuid():
                raise ValueError("socket path is already occupied")
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as probe:
                probe.settimeout(0.1)
                try:
                    probe.connect(str(path))
                except OSError as error:
                    if error.errno != errno.ECONNREFUSED:
                        raise
                else:
                    raise ValueError("another observer is listening")
            if path.lstat().st_ino != info.st_ino:
                raise ValueError("socket path changed during recovery")
            path.unlink()
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
            server.bind(str(path))
            inode = path.lstat().st_ino
            try:
                path.chmod(0o600)
                server.listen(8)
                server.settimeout(0.2)
                if ready:
                    ready.set()
                while not stop.is_set():
                    try:
                        connection, _ = server.accept()
                    except socket.timeout:
                        continue
                    with connection:
                        status = handle(connection, observer)
                    if on_status:
                        on_status(status)
            finally:
                # Only remove the socket we created, even if the path changed.
                if path.exists() and path.lstat().st_ino == inode:
                    path.unlink()


def main():
    from threading import Event
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--socket", required=True, type=Path)
    parser.add_argument("--key-file", required=True, type=Path)
    args = parser.parse_args()
    telemetry = ObservationTelemetry()
    observer = None
    try:
        key = read_key(args.key_file.absolute())
        observer = PortageMonitor(api_transport(key), telemetry.result)
        serve(args.socket, observer, Event(), on_status=telemetry.admission)
    except KeyboardInterrupt:
        pass
    except BlockingIOError:
        parser.exit(3, "An observation worker is already running.\n")
    except (OSError, ValueError):
        parser.exit(2, "Observation worker could not start; check private paths and permissions.\n")
    finally:
        if observer:
            observer.close()
        telemetry.summary()


class ObservationTelemetry:
    """Process-lifetime aggregate counts and sanitized per-result records."""
    def __init__(self, emit=None):
        self._emit = emit or (lambda record: print(json.dumps(record, sort_keys=True), flush=True))
        self._lock = Lock()
        self._admissions = Counter()
        self._results = Counter()
        self._verdicts = Counter()

    def admission(self, status):
        with self._lock:
            self._admissions[status] += 1
            self._summary()

    def result(self, _, result):
        with self._lock:
            self._results[result["status"]] += 1
            if result["status"] == "observed":
                self._verdicts[result["verdict"]] += 1
            self._emit(dict(result, event="observation"))
            self._summary()

    def _summary(self):
        self._emit({"event": "summary", "version": MONITOR_VERSION, "admissions": dict(self._admissions),
                    "results": dict(self._results), "verdicts": dict(self._verdicts)})

    def summary(self):
        with self._lock:
            self._summary()


if __name__ == "__main__":
    main()
