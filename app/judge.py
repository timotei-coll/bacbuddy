"""Check a student's C/C++ program by compiling and running it on tests.

The program never runs inside the app: it goes to the judge on the server (deploy/judge), a
separate locked systemd service with no network and no access to the app's files, through a
local socket only the app's user can open. Here we only send the code and the test inputs and
compare what comes back with the expected outputs, which never leave the app.

Outputs are compared by their words/numbers (spaces and new lines don't matter), as an examiner
would read the screen; for "lines" problems ("not necessarily in this order") the lines may come in
any order. A test can also be big and generated ({"gen": name, "seed": n}, see app/program_gen.py).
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


def _ask(source: str, inputs: list, time_limit: float, infile: str = "", outfile: str = "") -> dict:
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(TIMEOUT)
    try:
        s.connect(SOCKET)
        s.sendall((json.dumps({"source": source, "inputs": inputs, "time": time_limit, "infile": infile, "outfile": outfile}) + "\n").encode())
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


def same_output(got: str, expected: str, compare: str = "tokens") -> bool:
    if compare == "semicolon":          # pieces ending in ';', in any order (2027 model III.1)
        pieces = lambda x: sorted(" ".join(p.split()) for p in x.split(";") if p.strip())
        return pieces(got) == pieces(expected) and got.strip().endswith(";") == expected.strip().endswith(";")
    if compare == "lines":
        lines = lambda x: sorted(" ".join(l.split()) for l in x.splitlines() if l.strip())
        return lines(got) == lines(expected)
    return got.split() == expected.split()


def test_input(t: dict) -> str:
    if "gen" in t:
        from app.program_gen import generate
        return generate(t["gen"], t.get("seed", 1))
    return t["in"]


def _short(text: str, limit: int = 400) -> str:
    """A big generated test is shown only by its beginning."""
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(None, 1)[0] + " …"


def run_tests(source: str, tests: list, time_limit: float = 1.0, infile: str = "", outfile: str = "",
              compare: str = "tokens") -> dict:
    """tests = [{"in": "...", "out": "..."}] (or {"gen", "seed", "out"}). Returns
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
        reply = _ask(source, [test_input(t) for t in tests], time_limit, infile, outfile)
    finally:
        SLOTS.release()
    if reply.get("error"):
        raise JudgeError(reply["error"])
    if not reply.get("compiled"):
        return {"compiled": False, "compile_error": reply.get("compile_error", ""), "passed": 0,
                "total": len(tests), "tests": []}
    out = []
    for t, r in zip(tests, reply.get("runs", [])):
        ok = r.get("status") == "ok" and same_output(r.get("out", ""), t["out"], compare)
        out.append({"ok": ok, "status": r.get("status", "error"), "in": _short(test_input(t)),
                    "expected": _short(t["out"], 2000), "got": _short(r.get("out", ""), 2000)})
    return {"compiled": True, "compile_error": "", "passed": sum(x["ok"] for x in out), "total": len(tests),
            "tests": out}
