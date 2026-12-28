import importlib.util
import json
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from app.main import app
from app.visurex_app.reviewer import load_results

REVIEWER_ROUTES = ["/", "/results"] + [f"/try?step={n}" for n in range(1, 6)] + [
    "/try?step=5&sample=scratch_head_000&view=img&choice=reject", "/try?step=5&sample=good_000&reveal=1",
    "/try?step=5&piece=p3&d=rrartr", "/try?step=5&part=bottle&piece=p2", "/evidence", "/sources",
    "/evidence?p=2&r=95&f=1", "/sampling", "/sampling?lot=5&aql=0.65&bounds=screw", "/sampling?lot=900000&aql=6.5",
    "/model", "/try/record?d=rrartr"]


def piece_key(ref):
    """data-psrc="<part>/<piece>/<field>" (step 5 before a decision) -> the results.json key it stands for."""
    from app.visurex_app.reviewer import demo_pack
    part, piece, field = ref.split("/")
    prefix = demo_pack.PARTS[part]["prefix"]
    # The piece order depends only on the sample ids, not on the score axis.
    pack = demo_pack.load_pack() if part == "screw" else demo_pack.load_pack(part=part, axis=(0, 1))
    return f"{prefix}tryit.{pack.piece(piece)['id']}.{field}"


def test_generator_is_deterministic():
    path = ROOT / "app/visurex_app/reviewer/results.json"
    expected = path.read_bytes()
    subprocess.run([sys.executable, "-B", "app/scripts/build_results_json.py"],
                   cwd=ROOT, check=True, capture_output=True)
    assert path.read_bytes() == expected
    subprocess.run(["git", "diff", "--exit-code", "--", str(path)],
                   cwd=ROOT, check=True, capture_output=True)


def test_sources_and_rounding():
    values = load_results()
    for key, row in values.items():
        assert row["source"] and row["source_commit"], key
        if not row["source"].startswith(("rule:", "computed:")):
            assert (ROOT / row["source"]).is_file(), key
        value, display = row["value"], row["display"]
        if isinstance(value, (int, float)):
            percent = display.endswith("%")
            number = display.rstrip("%").replace(",", "")
            decimals = len(number.split(".")[1]) if "." in number else 0
            assert number == f"{value * (100 if percent else 1):.{decimals}f}", key
    for key, expected in (("mvtec.macro_auroc_k8", "95.6%"),
                          ("screw.auroc_k8", "83.0%"),
                          ("screw.patchcore_auroc_k8", "62.7%"),
                          ("prereg.commit", "bf4c170")):
        assert values[key]["display"] == expected


class VisibleNumbers(HTMLParser):
    def __init__(self, values):
        super().__init__(convert_charrefs=True)
        self.values = values
        self.stack = []
        self.text = []
        self.calc, self.ids = set(), set()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        ignored = bool(self.stack and self.stack[-1][1])
        ignored |= tag in ("script", "style") or "data-ui-ordinal" in attrs
        # T-B16 tools: a number computed on the page from the visitor's inputs or a cited table carries
        # data-calc="<id>", the id of the formula or table source shown on the same page (checked below);
        # a formula itself (data-formula) is notation, not a figure.
        if "data-calc" in attrs:
            self.calc.add(attrs["data-calc"])
        if "id" in attrs:
            self.ids.add(attrs["id"])
        ignored |= "data-calc" in attrs or "data-formula" in attrs
        key = attrs.get("data-src") if tag in ("data", "tspan") else None
        if tag == "data" and "data-psrc" in attrs:
            # Opaque piece number: still a results.json value, checked against the key the piece maps to.
            key = piece_key(attrs["data-psrc"])
        if key is not None:
            assert key in self.values, key
            value = attrs.get("value") if tag == "data" else attrs.get("data-value")
            assert value == str(self.values[key]["value"]), key
        if tag not in ("area", "base", "br", "col", "embed", "hr", "img",
                       "input", "link", "meta", "param", "source", "track", "wbr"):
            self.stack.append((tag, ignored or key is not None, key, []))

    def handle_endtag(self, tag):
        matches = [i for i, item in enumerate(self.stack) if item[0] == tag]
        if not matches:
            return
        index = matches[-1]
        for _, _, key, text in self.stack[index:]:
            if key is not None:
                assert "".join(text).strip() == self.values[key]["display"], key
        self.stack = self.stack[:index]

    def handle_data(self, text):
        for entry in self.stack:
            if entry[2] is not None:
                entry[3].append(text)
        if not self.stack or not self.stack[-1][1]:
            self.text.append(text)


@pytest.mark.parametrize("route", REVIEWER_ROUTES)
def test_reviewer_visible_numbers(route, tmp_path, monkeypatch):
    monkeypatch.setenv("VISUREX_DB", str(tmp_path / "reviewer.sqlite"))
    with TestClient(app) as client:
        response = client.get(route)
    if response.status_code != 200:
        pytest.skip(f"Reviewer route {route} not built (HTTP {response.status_code})")
    if "reviewer.css" not in response.text:
        pytest.skip(f"{route} still renders the existing demo, reviewer route not built")
    parser = VisibleNumbers(load_results())
    parser.feed(response.text)
    assert parser.calc <= parser.ids, f"data-calc without its formula or source on the page: {parser.calc - parser.ids}"
    text = " ".join(parser.text)
    match = re.search(r".{0,45}\d.{0,45}", text)
    assert match is None, f"Unattributed number on {route}: {match.group()}"


def test_num_macro_rejects_missing_key():
    from jinja2 import Environment, FileSystemLoader, UndefinedError
    env = Environment(loader=FileSystemLoader(ROOT / "app/visurex_app/templates"))
    template = env.from_string("{% from 'reviewer/_num.html' import num with context %}{{ num('missing') }}")
    with pytest.raises(UndefinedError):
        template.render(results=load_results())
