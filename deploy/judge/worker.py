#!/usr/bin/python3
"""BacBuddy judge worker: compiles one C++ program and runs it on the given inputs.

It runs once per request, started by systemd (bacbuddy-judge.socket, Accept=yes) inside a locked
unit (bacbuddy-judge@.service): a throw-away user, no network, no access to the app's files, a
private /tmp, a memory and process cap for the whole unit. On top of that each step gets its own
time, memory and file-size limits here.

Protocol (on the socket): one JSON line in
    {"source": "<C++ code>", "inputs": ["<stdin of test 1>", ...], "time": 1.0,
     "infile": "bac.txt", "outfile": "bac.txt"}
("infile": each input is put in that file instead of on the keyboard; "outfile": the output is read
from that file instead of the screen; both optional, as in the BAC subject III.3 problems)
and one JSON line out
    {"compiled": true|false, "compile_error": "...", "runs": [{"out": "...", "status": "ok|time|memory|output|error|skipped", "code": 0}]}
The expected outputs never come here: the app compares them.
"""
import json
import os
import re
import resource
import signal
import subprocess
import sys
import tempfile

MAX_IN = 8 << 20           # bytes of request (one big test can have 10^5 numbers)
MAX_OUT = 64 * 1024        # bytes of program output kept per test
MAX_TESTS = 20
GPP = "/usr/bin/g++"


def _limits(cpu, mem, fsize):
    def apply():
        resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))
        resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
        resource.setrlimit(resource.RLIMIT_FSIZE, (fsize, fsize))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        os.setsid()
    return apply


def _run(cmd, cwd, stdin_text, cpu, mem, fsize, wall):
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        p = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE, stdout=out, stderr=err,
                             preexec_fn=_limits(cpu, mem, fsize), env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"})
        timed_out = False
        try:
            p.communicate(stdin_text.encode("utf-8", "replace"), timeout=wall)
        except subprocess.TimeoutExpired:
            timed_out = True
        except BrokenPipeError:
            pass
        finally:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            p.wait()
        out.seek(0)
        err.seek(0)
        return p.returncode, timed_out, out.read(MAX_OUT).decode("utf-8", "replace"), err.read(8000).decode("utf-8", "replace")


def main():
    raw = sys.stdin.buffer.readline(MAX_IN)
    try:
        req = json.loads(raw)
        source = str(req["source"])
        inputs = [str(x) for x in req.get("inputs", [])][:MAX_TESTS]
        tlimit = min(max(float(req.get("time", 1.0)), 0.2), 3.0)
        infile, outfile = req.get("infile") or "", req.get("outfile") or ""
        if not all(f == "" or re.fullmatch(r"[a-z]{1,12}\.(txt|in|out)", f) for f in (infile, outfile)):
            raise ValueError("bad file name")
    except (ValueError, KeyError, TypeError):
        print(json.dumps({"error": "bad_request"}), flush=True)
        return
    with tempfile.TemporaryDirectory() as work:
        with open(os.path.join(work, "main.cpp"), "w", encoding="utf-8") as f:
            f.write(source)
        code, timed_out, _, err = _run([GPP, "-std=c++17", "-O2", "-pipe", "-o", "prog", "main.cpp"],
                                       work, "", cpu=15, mem=1 << 30, fsize=64 << 20, wall=20)
        if code != 0 or timed_out:
            msg = "compilation took too long" if timed_out else err
            print(json.dumps({"compiled": False, "compile_error": msg.replace(work + "/", "")[:3000]}), flush=True)
            return
        runs, slow = [], 0
        for text in inputs:
            if slow >= 2:                       # it hangs: don't make the student wait for every test
                runs.append({"out": "", "status": "skipped", "code": None})
                continue
            for name in {infile, outfile} - {""}:      # nothing left over from the test before
                try:
                    os.remove(os.path.join(work, name))
                except FileNotFoundError:
                    pass
            if infile:
                with open(os.path.join(work, infile), "w", encoding="utf-8") as f:
                    f.write(text)
            code, timed_out, out, err = _run(["./prog"], work, "" if infile else text, cpu=int(tlimit) + 1,
                                             mem=256 << 20, fsize=1 << 20, wall=tlimit + 1.0)
            if outfile:
                try:
                    with open(os.path.join(work, outfile), "rb") as f:
                        out = f.read(MAX_OUT).decode("utf-8", "replace")
                except OSError:
                    out = ""
            if timed_out or code == -signal.SIGXCPU or code == -signal.SIGKILL:
                status = "time"
            elif code == -signal.SIGSEGV and "bad_alloc" not in err:
                status = "error"
            elif code == -signal.SIGXFSZ:
                status = "output"
            elif code != 0 and ("bad_alloc" in err or code == -signal.SIGABRT and "alloc" in err):
                status = "memory"
            elif code != 0:
                status = "error"
            else:
                status = "ok"
            slow += status == "time"
            runs.append({"out": out, "status": status, "code": code})
        print(json.dumps({"compiled": True, "runs": runs}), flush=True)


if __name__ == "__main__":
    main()
