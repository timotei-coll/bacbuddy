"""The jury's private page: bacbuddy.app/juriu/<token>. The token is random, made once on the server and kept
in its database (never in the public repo). Print the link with:  python -m evals.jury"""
import hmac
import secrets

from app import db

KEY = "jury-token"


def token() -> str:
    t = (db.state_get(KEY) or {}).get("t")
    if not t:
        t = secrets.token_urlsafe(18)
        db.state_put(KEY, {"t": t})
    return t


def ok(given: str) -> bool:
    return bool(given) and hmac.compare_digest(str(given), token())


if __name__ == "__main__":
    print("https://bacbuddy.app/juriu/" + token())
