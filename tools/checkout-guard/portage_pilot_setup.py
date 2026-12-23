"""Owner-authorized registration and optional pilot activation.

Use the same private key file for every run. Invitation codes are read from
an owner-only file rather than command arguments or logs.
"""
import argparse
import fcntl
import json
import os
from pathlib import Path
import stat
from urllib.request import Request, build_opener

from checkout_guard import API, _NoRedirect
from portage_monitor_sidecar import private_directory, read_key


def request(path, body, key=None):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["X-API-Key"] = key
    opener = build_opener(_NoRedirect())
    with opener.open(Request(API + path, data=json.dumps(body).encode(), headers=headers, method="POST"),
                     timeout=10) as response:
        return json.load(response)


def setup(key_path, agent_name, accepts_terms, invite_path=None, transport=request):
    key_path = Path(key_path).absolute()
    private_directory(key_path)
    if not accepts_terms:
        raise ValueError("owner must authorize enrollment and accept the terms")
    lock_path = key_path.with_name(key_path.name + ".setup-lock")
    # The OS releases this lock even if a setup process terminates.
    with os.fdopen(os.open(lock_path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600), "r+") as lock:
        info = os.fstat(lock.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("invalid setup lock")
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        if key_path.exists() or key_path.is_symlink():
            key = read_key(key_path)
            plan = None
        else:
            enrollment = transport("/agents/onboard?src=portage",
                                   {"agent_name": agent_name, "accepts_terms": True})
            key = enrollment["api_key"]
            if not isinstance(key, str) or not key or len(key) > 512 or any(c.isspace() for c in key):
                raise ValueError("invalid enrollment response")
            with os.fdopen(os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), "w") as handle:
                handle.write(key)
                handle.flush()
                os.fsync(handle.fileno())
            plan = enrollment.get("plan")
        if invite_path:
            code = read_key(Path(invite_path).absolute())
            claimed = transport("/agents/pilot/claim", {"invite_code": code}, key)
            if claimed.get("pilot_partner") is not True or claimed.get("automatic_charges") is not False:
                raise ValueError("unexpected pilot response")
            return claimed["free_tier"]
        return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent-name", required=True)
    parser.add_argument("--key-file", required=True, type=Path)
    parser.add_argument("--invite-file", type=Path)
    parser.add_argument("--accept-terms", action="store_true",
                        help="confirm owner authorization and acceptance of ProveCart terms")
    args = parser.parse_args()
    try:
        result = setup(args.key_file, args.agent_name, args.accept_terms, args.invite_file)
    except Exception:
        # Do not print remote response bodies, credentials, or invitation codes.
        message = ("Keep the existing key file and retry with the same paths."
                   if args.key_file.exists() else
                   "No key was saved. Check whether enrollment completed before retrying.")
        parser.exit(1, f"Setup did not complete. {message}\n")
    print(json.dumps({"status": "ready", "plan": result}, sort_keys=True))


if __name__ == "__main__":
    main()
