"""Shared-password check for the FINCH Prototype 1 demo. Pure functions (no Streamlit) so they can be tested.

Password storage (hosted secrets, never in Git). Either:
  password_hash = "pbkdf2_sha256$<iterations>$<salt hex>$<hash hex>"   (recommended; made with tools/make_password_hash.py)
  password      = "plain text"                                          (simpler; compared in constant time)
The password is never printed, logged or put in a URL.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time

ITERATIONS = 240_000
MAX_FAILS_SESSION = 5          # then a growing wait for this visitor
MAX_FAILS_GLOBAL = 30          # across all visitors within WINDOW_S: everyone waits LOCKOUT_S
WINDOW_S = 600
LOCKOUT_S = 300


def make_hash(password: str, iterations: int = ITERATIONS) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${dk.hex()}"


def verify(candidate: str, password: str | None = None, password_hash: str | None = None) -> bool:
    """True only for the exact password. Returns False (never raises) for any malformed configuration."""
    if not candidate:
        return False
    try:
        if password_hash:
            algo, it, salt, want = password_hash.split("$")
            if algo != "pbkdf2_sha256":
                return False
            got = hashlib.pbkdf2_hmac("sha256", candidate.encode("utf-8"), bytes.fromhex(salt), int(it))
            return hmac.compare_digest(got.hex(), want)
        if password:
            a = hashlib.sha256(candidate.encode("utf-8")).digest()
            b = hashlib.sha256(password.encode("utf-8")).digest()
            return hmac.compare_digest(a, b)
    except Exception:
        return False
    return False


def session_wait(fails: int) -> int:
    """Seconds this visitor must wait after `fails` wrong attempts in a row (0 for the first few)."""
    return 0 if fails < MAX_FAILS_SESSION else min(300, 15 * 2 ** (fails - MAX_FAILS_SESSION))


class GlobalLimiter:
    """Counts wrong attempts from every visitor in one process. Too many in a short time -> short lockout for everyone."""

    def __init__(self, now=time.time):
        self.now = now
        self.fails: list[float] = []
        self.locked_until = 0.0

    def wait_s(self) -> int:
        return max(0, int(self.locked_until - self.now() + 0.999))

    def record_fail(self):
        t = self.now()
        self.fails = [x for x in self.fails if t - x < WINDOW_S] + [t]
        if len(self.fails) >= MAX_FAILS_GLOBAL:
            self.locked_until = t + LOCKOUT_S
            self.fails = []

    def record_success(self):
        pass
