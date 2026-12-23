"""Check a student's C/C++ program by compiling and running it on tests.

The program never runs inside the app: it goes to the judge on the server (deploy/judge), a
separate locked systemd service with no network and no access to the app's files, through a
local socket only the app's user can open. Here we only send the code and the test inputs and
compare what comes back with the expected outputs, which never leave the app.

Outputs are compared by their words/numbers (spaces and new lines don't matter), as an examiner
would read the screen.
"""
import json
import os
import socket
import threading

SOCKET = os.environ.get("BACBUDDY_JUDGE", "/run/bacbuddy-judge.sock")
MAX_SOURCE = 20_000
SLOTS = threading.BoundedSemaphore(3)       # programs compiled at the same time
TIMEOUT = 70


class JudgeError(Exception):
    pass


def available() -> bool:
    return hasattr(socket, "AF_UNIX") and os.path.exists(SOCKET)


def _ask(source: str, inputs: list, time_limit: float) -> dict:
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(TIMEOUT)
    try:
        s.connect(SOCKET)
        s.sendall((json.dumps({"source": source, "inputs": inputs, "time": time_limit}) + "\n").encode())
        data = b""
        while len(data) < 4 << 20:
            chunk = s.recv(65536)
            if not chunk:
                break
            data += chunk
    except OSError as exc:
        raise JudgeError(str(exc)) from exc
    finally:
        s.close()
    try:
        return json.loads(data)
    except ValueError as exc:
        raise JudgeError("bad judge reply") from exc


def same_output(got: str, expected: str) -> bool:
    return got.split() == expected.split()


def run_tests(source: str, tests: list, time_limit: float = 1.0) -> dict:
    """tests = [{"in": "...", "out": "..."}]. Returns
    {"compiled", "compile_error", "passed", "total", "tests": [{"ok", "status", "in", "expected", "got"}]}."""
    source = str(source or "")
    if not source.strip():
        return {"error": "empty"}
    if len(source) > MAX_SOURCE:
        return {"error": "too_long"}
    if not available():
        return {"error": "judge_unavailable"}
    if not SLOTS.acquire(timeout=30):
        return {"error": "busy"}
    try:
        reply = _ask(source, [t["in"] for t in tests], time_limit)
    finally:
        SLOTS.release()
    if reply.get("error"):
        raise JudgeError(reply["error"])
    if not reply.get("compiled"):
        return {"compiled": False, "compile_error": reply.get("compile_error", ""), "passed": 0,
                "total": len(tests), "tests": []}
    out = []
    for t, r in zip(tests, reply.get("runs", [])):
        ok = r.get("status") == "ok" and same_output(r.get("out", ""), t["out"])
        out.append({"ok": ok, "status": r.get("status", "error"), "in": t["in"], "expected": t["out"],
                    "got": r.get("out", "")[:2000]})
    return {"compiled": True, "compile_error": "", "passed": sum(x["ok"] for x in out), "total": len(tests),
            "tests": out}
