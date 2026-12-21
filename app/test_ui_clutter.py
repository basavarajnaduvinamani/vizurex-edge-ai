from html.parser import HTMLParser

from fastapi.testclient import TestClient

from app.main import app


class PageStructure(HTMLParser):
    def __init__(self):
        super().__init__()
        self.footers = 0
        self.primary = 0
        self.nav_links = 0
        self.in_nav = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "footer":
            self.footers += 1
        if "btn-primary" in attrs.get("class", "").split():
            self.primary += 1
        if tag == "nav":
            self.in_nav = True
        if self.in_nav and tag == "a":
            self.nav_links += 1

    def handle_endtag(self, tag):
        if tag == "nav":
            self.in_nav = False


def test_demo_page_structure(tmp_path, monkeypatch):
    monkeypatch.setenv("VISUREX_DB", str(tmp_path / "clutter.sqlite"))
    client = TestClient(app)
    roles = {
        "owner": ["reports","station","register","audit","parts","ncr","import","part/W-12?tab=Evidence"],
        "lead": ["today","register","parts","station","ncr","record/NCR-01","record/NCR-02",
                 "settle","handover","decision/L-111","lot/L-112"],
        "senior": ["today","bench","settle","handover"],
        "inspector": ["today","bench/L-115","decision/L-115","part/P-3"],
    }
    for role, paths in roles.items():
        client.post(f"/signin/{role}")
        for path in paths:
            response = client.get(f"/{path}")
            assert response.status_code == 200, (role, path)
            parser = PageStructure()
            parser.feed(response.text)
            assert parser.footers == 0 and parser.primary <= 1, (role, path)
            # Extra destinations in the role's More disclosure are tested
            # separately against computed visibility in Playwright.
            assert parser.nav_links <= (8 if role in {"lead","owner"} else 3), (role, path)
            assert response.text.count("<figcaption>Sample image") <= 1
