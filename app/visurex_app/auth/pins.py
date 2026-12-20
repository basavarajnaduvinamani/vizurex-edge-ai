"""Salted PIN hashes and plant-scoped sign-in lockouts."""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from .. import audit
from ..db import SQLiteDatabase

LOCKOUT = "Too many tries. This tile unlocks in 1 minute."


class SignInError(ValueError):
    pass


def _digest(pin: str, salt: bytes) -> bytes:
    return hashlib.scrypt(pin.encode("ascii"), salt=salt, n=16384, r=8, p=1)


def hash_pin(pin: str, *, digits: int = 4) -> str:
    if len(pin) != digits or not pin.isascii() or not pin.isdecimal():
        raise ValueError(f"Use a {digits}-digit PIN.")
    salt = secrets.token_bytes(16)
    return f"{salt.hex()}:{_digest(pin, salt).hex()}"


def verify_pin(pin: str, encoded: str | None, *, digits: int = 4) -> bool:
    if not encoded or len(pin) != digits or not pin.isascii() or not pin.isdecimal():
        return False
    salt, digest = encoded.split(":", 1)
    return hmac.compare_digest(_digest(pin, bytes.fromhex(salt)), bytes.fromhex(digest))


def sign_in(db: SQLiteDatabase, plant_id: str, user_id: int, pin: str,
            *, now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    with db.transaction() as conn:
        user = conn.execute(
            "SELECT * FROM user WHERE plant_id=? AND id=? AND active=1", (plant_id, user_id)
        ).fetchone()
        if user is None:
            raise SignInError("Choose an active person.")
        if user["locked_until"] and datetime.fromisoformat(user["locked_until"]) > now:
            raise SignInError(LOCKOUT)
        if verify_pin(pin, user["pin_hash"]):
            conn.execute("UPDATE user SET failed_tries=0,locked_until=NULL WHERE plant_id=? AND id=?",
                         (plant_id, user_id))
            audit.record(conn, plant_id, user_id, "sign_in", "user", user_id, {})
            return user["role"]
        tries = 1 if user["locked_until"] else user["failed_tries"] + 1
        locked = (now + timedelta(seconds=60)).isoformat() if tries >= 3 else None
        conn.execute("UPDATE user SET failed_tries=?,locked_until=? WHERE plant_id=? AND id=?",
                     (tries, locked, plant_id, user_id))
        audit.record(conn, plant_id, user_id, "sign_in_failed", "user", user_id, {"locked": bool(locked)})
    raise SignInError(LOCKOUT if locked else "PIN did not match.")
