"""Add a name to the site-rule denylist as a sha256 hash, without echoing it.

Usage: python app/scripts/add_denylist.py "<name or 2-3 word phrase>"
The name is lower-cased and split into words exactly as test_site_rules.py does.
Only the hash goes into the tracked file app/tests/fixtures/site_denylist.sha256.
The plain word also goes into the untracked app/tests/fixtures/.denylist.local.
"""
import hashlib
import re
import sys
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[1] / "tests/fixtures"
HASHES = FIXTURES / "site_denylist.sha256"
LOCAL = FIXTURES / ".denylist.local"


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def digest(phrase):
    return hashlib.sha256(" ".join(words(phrase)).encode()).hexdigest()


def main(names):
    known = set(HASHES.read_text().split()) if HASHES.is_file() else set()
    for name in names:
        if not 1 <= len(words(name)) <= 3:
            sys.exit(1)
        value = digest(name)
        if value not in known:
            known.add(value)
            with LOCAL.open("a", encoding="utf-8") as handle:
                handle.write(" ".join(words(name)) + "\n")
    HASHES.write_text("".join(h + "\n" for h in sorted(known)))


if __name__ == "__main__":
    main(sys.argv[1:])
