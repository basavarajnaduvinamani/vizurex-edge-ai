"""Reviewer-link site rules as failing checks (T-B6).

The repo is public, so plant, company and real person names are stored only as
sha256 hashes of lower-cased 1-3 word phrases (app/scripts/add_denylist.py).
"""
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import re
import sys

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from app.main import app

PKG = ROOT / "app/visurex_app"
PAGES = ["/", "/results"] + [f"/try?step={n}" for n in range(1, 6)] + ["/evidence"]
DENY = set((Path(__file__).parent / "fixtures/site_denylist.sha256").read_text().split())
DENY_RE = [r"pilot\s*\d", r"plant name"]
DEMO_PEOPLE = ["ananya", "meera", "dev", "kiran", "asha"]
GLASSES = [r"glasses", r"meta ray", r"smart glasses", r"wearable"]
CLAIMS = [r"proven", r"guarantee", r"99\s*%", r"1\s*% false", r"(<=|≤|&le;)\s*5\s*%",
          r"\d\s*(ms|fps)\b", r"accuracy[^.]{0,40}\d\s*%"]
LICENCE = "MVTec AD (CC BY-NC-SA 4.0)"


class Visible(HTMLParser):
    """Visible text, with and without the "We do not claim" box, plus img/a attributes."""
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.text, self.claims_text, self.imgs, self.links = [], [], [], [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "img":
            self.imgs.append(attrs.get("src", ""))
        if tag == "a":
            self.links.append(attrs.get("href", ""))
        if tag in ("form",):
            self.links.append(attrs.get("action", ""))
        if tag in self.VOID:
            return
        _, hidden, in_not = self.stack[-1] if self.stack else ("", False, False)
        self.stack.append((tag, hidden or tag in ("script", "style"),
                           in_not or attrs.get("data-claims") == "not"))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        hidden, in_not = (self.stack[-1][1], self.stack[-1][2]) if self.stack else (False, False)
        if hidden:
            return
        self.text.append(data)
        if not in_not:
            self.claims_text.append(data)


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def denied(text):
    w = words(text)
    for size in (1, 2, 3):
        for i in range(len(w) - size + 1):
            if hashlib.sha256(" ".join(w[i:i + size]).encode()).hexdigest() in DENY:
                return True
    return any(re.search(p, text.lower()) for p in DENY_RE)


@pytest.fixture(scope="module")
def pages(tmp_path_factory):
    import os
    os.environ["VISUREX_DB"] = str(tmp_path_factory.mktemp("rules") / "rules.sqlite")
    out = {}
    with TestClient(app) as client:
        for route in PAGES:
            response = client.get(route)
            assert response.status_code == 200, route
            parser = Visible()
            parser.feed(response.text)
            out[route] = (response.text, parser)
    return out


CREDIT_RE = re.compile(r'<span class="ft-cr" data-credit[^>]*>.*?</span>', re.S)
CREDITS_FILE = "_credits.html"


def scanned_files():
    files = [p for p in (PKG / "templates/reviewer").rglob("*.html") if p.name != CREDITS_FILE]
    files += [p for p in (PKG / "static").glob("reviewer*") if p.is_file()]
    files += list((PKG / "static/reviewer").glob("*"))
    files += list((PKG / "static/demo/mvtec_screw").glob("*.json"))
    files += [PKG / "reviewer/results.json", PKG / "reviewer/checks.json"]
    return files


def test_denylist_is_seeded():
    assert len(DENY) >= 10 and all(re.fullmatch(r"[0-9a-f]{64}", h) for h in DENY)


@pytest.mark.parametrize("route", PAGES)
def test_no_plant_company_or_person_names(pages, route):
    html, _ = pages[route]
    # The owner-approved author/guide credit (reviewer/_credits.html, [data-credit]) is the only exemption.
    html = CREDIT_RE.sub("", html)
    parser = Visible()
    parser.feed(html)
    text = " ".join(parser.text)
    assert not denied(text), f"denylisted name on {route}"
    assert not denied(html), f"denylisted name in the markup of {route}"
    for name in DEMO_PEOPLE:
        assert name not in words(text), f"fictional demo person on {route}"


def test_no_names_in_reviewer_files():
    for path in scanned_files():
        assert not denied(path.read_text(encoding="utf-8", errors="ignore")), path.name


@pytest.mark.parametrize("route", PAGES)
def test_no_glasses(pages, route):
    text = " ".join(pages[route][1].text).lower()
    for pattern in GLASSES:
        assert not re.search(pattern, text), f"{pattern} on {route}"


def test_no_glasses_in_reviewer_files():
    for path in scanned_files():
        text = path.read_text(encoding="utf-8", errors="ignore").lower()
        for pattern in GLASSES:
            assert not re.search(pattern, text), f"{pattern} in {path.name}"


@pytest.mark.parametrize("route", PAGES)
def test_no_claims_outside_the_not_claim_box(pages, route):
    text = " ".join(pages[route][1].claims_text).lower()
    for pattern in CLAIMS:
        match = re.search(pattern, text)
        assert not match, f"claim {match.group()!r} on {route}"


@pytest.mark.parametrize("route", PAGES)
def test_images_are_mvtec_or_svg(pages, route):
    for src in pages[route][1].imgs:
        # Try it step 5 serves the same MVTec screw files under opaque piece names (/try/img/p<N>/<kind>).
        assert src.startswith("/static/demo/mvtec_screw/") or src.endswith(".svg") or re.fullmatch(
            r"/try/img/p\d/(image|heat|full|thumb)", src), src


@pytest.mark.parametrize("route", PAGES)
def test_no_links_to_classic(pages, route):
    assert not any(link.startswith("/classic") or link.startswith("/sample-check/classic")
                   for link in pages[route][1].links), route


@pytest.mark.parametrize("route", PAGES)
def test_labels(pages, route):
    html, parser = pages[route]
    text = " ".join(parser.text)
    if "/static/demo/mvtec_screw/" in html or "MVTec" in text:
        assert LICENCE in text, route
    if route == "/":
        assert "not built" in text
    if route.startswith("/try"):
        assert "Replay of a recorded run — no live model" in text


@pytest.mark.parametrize("route", PAGES)
def test_no_real_screw_promise(pages, route):
    text = " ".join(pages[route][1].text).lower()
    assert "this week" not in text and "real plant screws" not in text
