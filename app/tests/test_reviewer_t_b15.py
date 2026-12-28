"""T-B15 finish polish: meta and social tags, icons, manifest, OG image, caching and compression,
one precision per metric, copy rules (curly quotes, dates, prose counts) and the step-5 markup."""
import html
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.visurex_app.reviewer import load_results

APP = Path(__file__).resolve().parents[1]
STATIC = APP / "visurex_app/static"
PAGES = ["/", "/results", "/evidence", "/sources"] + [f"/try?step={n}" for n in range(1, 6)]
client = TestClient(app)


def meta(text, attr, name):
    match = re.search(rf'<meta {attr}="{re.escape(name)}" content=(["\'])(.*?)\1>', text)
    return html.unescape(match.group(2)) if match else None


def visible(text):
    body = text.split("<body", 1)[1].split(">", 1)[1]
    body = re.sub(r"<(script|style|svg)\b[\s\S]*?</\1>", " ", body)
    return html.unescape(re.sub(r"<[^>]+>", " ", body))


@pytest.mark.parametrize("route", PAGES + ["/no-such-page"])
def test_meta_and_social_tags_on_every_page(route):
    text = client.get(route, headers={"accept": "text/html"}).text
    description = meta(text, "name", "description")
    assert description and 60 <= len(description) <= 200, description
    assert meta(text, "property", "og:description") == description
    title = re.search(r"<title>(.*?)</title>", text).group(1)
    assert meta(text, "property", "og:title") == html.unescape(title)
    assert meta(text, "property", "og:type") == "website"
    assert meta(text, "property", "og:url").startswith("https://")
    image = meta(text, "property", "og:image")
    assert image.startswith("https://") and "/static/og.png?v=" in image
    assert (meta(text, "property", "og:image:width"), meta(text, "property", "og:image:height")) == ("1200", "630")
    assert meta(text, "name", "twitter:card") == "summary_large_image"
    assert meta(text, "name", "theme-color") == "#ffffff"
    for link in ('rel="apple-touch-icon"', 'rel="manifest"', 'type="image/png" sizes="32x32"', 'type="image/svg+xml"'):
        assert link in text, link


def test_descriptions_differ_per_page_and_try_titles_per_task():
    texts = {r: client.get(r).text for r in PAGES}
    assert len({meta(t, "name", "description") for t in texts.values()}) == len(PAGES)
    titles = [re.search(r"<title>(.*?)</title>", texts[f"/try?step={n}"]).group(1) for n in range(1, 6)]
    assert titles[1] == "Good pieces · Try it | VisureX" and len(set(titles)) == 5
    flow = client.get("/try?step=3", headers={"HX-Request": "true"}).text
    assert 'data-title="Defect examples · Try it | VisureX"' in flow


def test_og_image_and_icons():
    with Image.open(STATIC / "og.png") as image:
        assert image.size == (1200, 630)
    for path, size in (("icons/apple-touch-icon.png", 180), ("icons/favicon-32.png", 32),
                       ("icons/icon-192.png", 192), ("icons/icon-512.png", 512)):
        with Image.open(STATIC / path) as image:
            assert image.size == (size, size), path
        assert client.get("/static/" + path).status_code == 200
    for url in ("/static/og.png", "/apple-touch-icon.png", "/favicon.ico", "/static/favicon.svg"):
        assert client.get(url).status_code == 200, url
    response = client.get("/static/manifest.webmanifest")
    assert response.status_code == 200 and "manifest+json" in response.headers["content-type"]
    manifest = response.json()
    assert manifest["theme_color"] == "#ffffff" and manifest["start_url"] == "/"
    for icon in manifest["icons"]:
        assert client.get(icon["src"]).status_code == 200, icon


def test_static_cache_headers_and_compression():
    text = client.get("/").text
    css = re.search(r'href="(/static/reviewer\.css\?v=\w+)"', text).group(1)
    response = client.get(css, headers={"accept-encoding": "gzip"})
    assert response.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert response.headers.get("content-encoding") == "gzip"
    assert client.get("/static/fonts/barlow-400.woff2?v=1").headers["cache-control"].endswith("immutable")
    assert client.get("/static/og.png").headers["cache-control"] == "public, max-age=86400"
    image = client.get("/static/demo/mvtec_screw/good_000_160.webp", headers={"accept-encoding": "gzip"})
    assert "content-encoding" not in image.headers  # already compressed formats pass through
    page = client.get("/results", headers={"accept-encoding": "gzip"})
    assert page.headers.get("content-encoding") == "gzip"
    config = json.loads((APP / "vercel.json").read_text())
    rules = {(h["source"], bool(h.get("has"))): {x["key"]: x["value"] for x in h["headers"]} for h in config["headers"]}
    assert rules[("/static/(.*)", True)]["Cache-Control"] == "public, max-age=31536000, immutable"
    assert rules[("/static/(.*)", False)]["Cache-Control"] == "public, max-age=86400"
    assert rules[("/static/fonts/(.*)", False)]["Cache-Control"].endswith("immutable")


def test_fonts_preloaded_and_fallback_sized():
    text = client.get("/try?step=5").text
    for face in ("barlow-400", "barlow-600", "barlow-condensed-600"):
        assert f'<link rel="preload" href="/static/fonts/{face}.woff2?v=1" as="font"' in text, face
    css = (STATIC / "reviewer.css").read_text()
    for face in ("barlow-400", "barlow-600", "barlow-condensed-600"):
        assert f"url(/static/fonts/{face}.woff2?v=1)" in css  # same URL as the preload, so it is reused
    assert css.count('font-family:"VX-fb"') == 2 and 'font-family:"VXC-fb"' in css
    assert "size-adjust:95.9%" in css and "ascent-override" in css


def test_auroc_percent_one_decimal_everywhere():
    values = load_results()
    for key, row in values.items():
        if "auroc" in key:
            assert re.fullmatch(r"\d{1,3}\.\d%", row["display"]), (key, row["display"])


@pytest.mark.parametrize("route", PAGES + ["/try?step=5&d=rrartr&piece=p3"])
def test_copy_rules(route):
    text = visible(client.get(route).text)
    assert "'" not in text and '"' not in text, re.findall(r".{0,30}['\"].{0,30}", text)[:3]
    tight = html.unescape(re.sub(r"<[^>]+>", "", client.get(route).text.split("<body", 1)[1]))
    counts = re.sub(r"You: \d+/\d+|VisureX: \d+/\d+|ViT-S/\d+|DINOv\d|/\d{3}\.png", "", tight)
    # Prose counts read "29 of 29"; the spaced "29 / 29" of the big Evidence figures is a display, not prose.
    assert not re.search(r"\d/\d", counts), (route, re.findall(r".{20}\d/\d.{10}", counts)[:3])
    assert not re.search(r"\bDec \d", text) and "from January " not in text.replace("from January 2027", "")
    assert not re.search(r"\d(px|·k=)|px·", text)
    assert not re.search(r"(?<![\w/.-])0\d · ", text)


def test_step4_numeric_columns_and_status():
    text = client.get("/try?step=4").text
    assert '<th class="r">Target</th><th class="r">This replay</th>' in text
    # A real error reads Missed; too few pieces seen so far reads On track, never a failure.
    assert text.count('<span class="stv miss">Missed</span>') == 1 and text.count('<span class="stv track">On track</span>') == 1
    assert "Not met" not in text


def test_step5_picker_is_a_radio_group_with_thumbnails():
    text = client.get("/try?step=5").text
    group = re.search(r'<div class="picks[^"]*" role="radiogroup" aria-label="Pieces">', text)
    assert group
    radios = re.findall(r'role="radio" aria-checked="(true|false)"', text)
    assert radios.count("true") == 1 and len(radios) == 6
    assert re.findall(r'<img src="(/try/img/p\d/thumb)"', text) == [f"/try/img/p{i}/thumb" for i in range(1, 7)]
    thumb = client.get("/try/img/p1/thumb")
    with Image.open(__import__("io").BytesIO(thumb.content)) as image:
        assert max(image.size) == 160
    assert re.search(r'srcset="/try/img/p1/heat \d+w, /try/img/p1/heat1024 1024w"', text)
    assert client.get("/try/img/p1/heat1024").status_code == 200
    assert '<span class="hv">Pick a piece.</span><span class="tc">Tap a piece.</span>' in text
    assert "label stays hidden" not in visible(text)
    # Next: Evidence is secondary until every piece is decided.
    assert '<a class="btn" href="/evidence" hx-boost="false">Next: Evidence' in text
    done = client.get("/try?step=5&d=rrartr&piece=p1").text
    assert '<a class="btn pri" href="/evidence" hx-boost="false">Next: Evidence' in done


def test_hero_and_galleries_use_srcset():
    landing = client.get("/").text
    assert "thread_top_000_overlay_1024.webp 1024w" in landing
    assert 'Patch score: low <i></i> high' in landing
    results = client.get("/results").text
    assert results.count("_overlay_160.webp 160w") >= 6
    refs = client.get("/try?step=2").text
    assert refs.count("_160.webp 160w") == 16


def test_external_links_get_rel_noopener():
    for route in ("/", "/results", "/evidence", "/sources"):
        text = client.get(route).text
        links = re.findall(r'<a [^>]*href="https?://[^"]*"[^>]*>', text)
        assert links, route
        assert all('rel="noopener"' in a and "data-ext" in a for a in links), route


def test_scroll_regions_focusable_and_dl_valid():
    for route in ("/evidence", "/sources", "/try?step=4", "/results"):
        text = client.get(route).text
        assert not re.search(r'<div class="tscroll">', text), route
        assert all('tabindex="0"' in t and 'role="region"' in t for t in re.findall(r'<div class="tscroll"[^>]*>', text))
    evidence = client.get("/evidence").text
    dl = re.search(r'<dl class="mnum num">(.*?)</dl>', evidence, re.S).group(1)
    assert re.fullmatch(r"(<div><dt>.*?</dt><dd>.*?</dd></div>)+", dl, re.S)


def test_error_page_links_follow_the_nav_and_no_duplicate_footer():
    text = client.get("/no-such-page", headers={"accept": "text/html"}).text
    labels = re.findall(r'<li><a href="[^"]+"><b>([^<]+)</b>', text)
    assert labels == ["Overview", "Results &amp; method", "Try it", "Evidence"]
    assert text.count("reviewer preview") == 1 + text.count("VisureX reviewer preview. The")
    foot = re.search(r"<footer.*?</footer>", text, re.S).group()  # T-B19: the one shared footer, once
    assert text.count("<footer") == 1 and "data-bench-footer" in foot and 'class="ft-n"' not in foot


def test_css_rules_present():
    css = (STATIC / "reviewer.css").read_text()
    hand = css.split("/* ==== T-B15 finish polish ==== */", 1)[1]
    for rule in ("text-wrap:pretty", "text-wrap:balance", "font-variant-numeric:tabular-nums", "@media print",
                 "box-shadow:inset 0 0 0 2px var(--ink)", ".chip.replay::before{content:none}", "min-height:100dvh",
                 "@media (hover:none)", "footer .wrap::before"):
        assert rule in hand, rule
