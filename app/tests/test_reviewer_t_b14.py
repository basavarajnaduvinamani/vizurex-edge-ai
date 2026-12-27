"""T-B14: the hosted reviewer build has no exit to the old look; branded error pages; live-run card wording;
test-set browser (present and absent)."""
import re

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app, old_route

OLD = ["/bench", "/bench/L-115", "/register", "/register.xlsx", "/parts", "/part/W-12", "/ncr", "/ncr/1", "/station",
       "/station/replacement", "/settle", "/handover", "/audit", "/import", "/lot/L-110", "/today", "/about",
       "/welcome", "/signin", "/signin/inspector", "/classic", "/classic/index.html", "/sample-check/classic",
       "/quick-inspection", "/quick-inspection/start", "/plant", "/plant/x", "/reviewer/enter", "/reviewer/lot-book",
       "/record/N-1", "/decision/L-1", "/sort/L-1", "/reports", "/signout", "/action/decide/L-1"]
TO_TRY = {"/bench", "/bench/L-115", "/register", "/register.xlsx", "/parts", "/part/W-12"}
REVIEWER = ["/", "/results", "/try", "/try?step=5", "/evidence", "/sources", "/healthz", "/favicon.ico",
            "/static/reviewer.css", "/sample-check", "/try/img/p1/image"]


@pytest.fixture
def hosted(monkeypatch, tmp_path):
    monkeypatch.setenv("VISUREX_DB", str(tmp_path / "hosted.sqlite"))
    monkeypatch.setattr(main, "HOSTED", True)
    return TestClient(app)


@pytest.mark.parametrize("path", OLD)
def test_hosted_old_routes_redirect(hosted, path):
    for method in ("get", "post"):
        response = getattr(hosted, method)(path, follow_redirects=False)
        assert response.status_code == 302, (method, path)
        assert response.headers["location"] == ("/try?step=1" if path in TO_TRY else "/"), path


@pytest.mark.parametrize("path", REVIEWER)
def test_hosted_reviewer_routes_stay_open(hosted, path):
    assert old_route(path.split("?")[0]) is None
    response = hosted.get(path, follow_redirects=False)
    assert response.status_code in (200, 307), path


def test_hosted_404_and_403_are_branded_pages(hosted):
    response = hosted.get("/no-such-page")
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("text/html")
    assert "reviewer.css" in response.text and "Page not found" in response.text
    assert '<nav class="main"' in response.text and 'href="/try?step=1"' in response.text
    for gone in ("/classic", "/bench", "{\"detail\""):
        assert gone not in response.text
    page = main.error_page(403)
    assert page.status_code == 403 and "This page is closed" in page.body.decode() and "reviewer.css" in page.body.decode()


def test_local_demo_unchanged(tmp_path, monkeypatch):
    monkeypatch.setenv("VISUREX_DB", str(tmp_path / "local.sqlite"))
    client = TestClient(app)
    assert client.post("/reviewer/enter", follow_redirects=False).headers["location"] == "/bench"
    assert client.get("/bench").status_code == 200
    # API clients still get JSON errors locally; a browser gets the branded page.
    assert client.get("/no-such-page").json() == {"detail": "Not Found"}
    html = client.get("/no-such-page", headers={"accept": "text/html"})
    assert html.status_code == 404 and "reviewer.css" in html.text


def test_no_exit_links_on_reviewer_pages(tmp_path, monkeypatch):
    monkeypatch.setenv("VISUREX_DB", str(tmp_path / "links.sqlite"))
    client = TestClient(app)
    for route in ["/", "/results", "/try?step=1", "/try?step=5", "/evidence", "/sources"]:
        text = client.get(route).text
        links = re.findall(r'(?:href|action)="([^"]+)"', text)
        assert not [l for l in links if old_route(l.split("?")[0].split("#")[0]) and l.startswith("/")], route
        assert "Single-photo demo" not in text and "Enter as reviewer" not in text
