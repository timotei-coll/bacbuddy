"""BacBuddy Pro for the demo: no accounts yet, one access code (PRO_CODE in .env, "go" by default).

The code is checked here, on the server: a right code gives a pass (a random key) that the page
keeps only while it is open (sessionStorage). The AI features of Pro (the Profesor, the personal
problem of the day, the mock exam, the AI letters) refuse to work without a valid pass, so
reading the page's code is not enough to spend the AI budget.
Passes live in memory: a restart of the server asks for the code again.
"""
import hmac
import os
import secrets
import threading
import time

PASS_TTL = 12 * 3600                 # a pass lasts at most 12 hours (and only while the page is open)
TRIES, TRIES_WINDOW = 8, 600         # wrong codes: 8 per 10 minutes per visitor

_passes, _tries, _lock = {}, {}, threading.Lock()


def unlock(code: str, who: str) -> dict:
    now = time.time()
    with _lock:
        recent = [t for t in _tries.get(who, []) if now - t < TRIES_WINDOW]
        if len(recent) >= TRIES:
            return {"error": "too_many"}
        right = (os.environ.get("PRO_CODE") or "go").strip().lower()      # read now: .env is loaded by then
        if not hmac.compare_digest(str(code or "").strip().lower().encode(), right.encode()):
            _tries[who] = recent + [now]
            return {"error": "wrong"}
        for k in [k for k, exp in _passes.items() if exp < now]:      # old passes go
            del _passes[k]
        key = secrets.token_urlsafe(24)
        _passes[key] = now + PASS_TTL
        return {"pro": key}


def valid(key) -> bool:
    if not key or not isinstance(key, str):
        return False
    with _lock:
        exp = _passes.get(key)
        return bool(exp and exp > time.time())
