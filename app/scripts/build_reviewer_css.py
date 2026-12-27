"""Rebuild the generated part of static/reviewer.css from the final B2 mock-ups.

Usage: python app/scripts/build_reviewer_css.py MOCKUP_DIR
MOCKUP_DIR holds B2_landing.html, B2_results.html, B2_tryit.html, B2_evidence.html
(copy on the ops/inbox branch: ops/tasks/mockups/). Each page's inline <style> is
scoped to `.rv.pg-<page>` so that the four pages keep the exact cascade of their
mock-up. The embedded @font-face data is dropped (fonts are served from
/static/fonts). Everything after the HAND marker in reviewer.css is kept.
"""
import re
import sys
from pathlib import Path

DEST = Path(__file__).resolve().parents[1] / "visurex_app/static/reviewer.css"
HAND = "/* ==== hand-written (kept by build_reviewer_css.py) ==== */"
PAGES = ["landing", "results", "tryit", "evidence"]
FONTS = """@font-face{font-family:"VX";font-weight:400;font-display:swap;src:url(/static/fonts/barlow-400.woff2?v=1) format("woff2")}
@font-face{font-family:"VX";font-weight:600;font-display:swap;src:url(/static/fonts/barlow-600.woff2?v=1) format("woff2")}
@font-face{font-family:"VXC";font-weight:600;font-display:swap;src:url(/static/fonts/barlow-condensed-600.woff2?v=1) format("woff2")}
@font-face{font-family:"VX-fb";font-weight:400;src:local("Arial"),local("ArialMT"),local("Liberation Sans"),local("Helvetica");size-adjust:95.9%;ascent-override:104.3%;descent-override:20.9%;line-gap-override:0%}
@font-face{font-family:"VX-fb";font-weight:600;src:local("Arial Bold"),local("Arial-BoldMT"),local("Liberation Sans Bold"),local("Helvetica Bold");size-adjust:91.4%;ascent-override:109.4%;descent-override:21.9%;line-gap-override:0%}
@font-face{font-family:"VXC-fb";font-weight:600;src:local("Arial Bold"),local("Arial-BoldMT"),local("Liberation Sans Bold"),local("Helvetica Bold");size-adjust:78.2%;ascent-override:127.9%;descent-override:25.6%;line-gap-override:0%}"""


def parse(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out, i, n = [], 0, len(css)
    while i < n:
        j = css.find("{", i)
        if j < 0:
            break
        pre, depth, k = css[i:j].strip(), 0, j
        while k < n:
            depth += {"{": 1, "}": -1}.get(css[k], 0)
            if depth == 0:
                break
            k += 1
        inner = css[j + 1:k]
        out.append((pre, parse(inner) if pre.startswith(("@media", "@supports")) else inner.strip()))
        i = k + 1
    return out


def split_selectors(sel):
    parts, depth, cur = [], 0, ""
    for ch in sel:
        depth += {"(": 1, ")": -1}.get(ch, 0)
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    return parts + [cur]


def scope(sel, root):
    out = []
    for s in (x.strip() for x in split_selectors(sel)):
        if s in (":root", "html", "body"):
            out.append(root)
        elif s == "*":
            out.append(root + " *")
        elif s.startswith("body"):
            out.append(root + s[4:])
        elif s.startswith("html "):
            out.append(root + " " + s[5:])
        else:
            out.append(root + " " + s)
    return ",".join(out)


def emit(rules, root):
    lines = []
    for pre, body in rules:
        pre = re.sub(r"\s+", " ", pre)
        if isinstance(body, list):
            lines.append(pre + "{" + emit(body, root) + "}")
        elif pre.startswith(("@keyframes", "@font-face")):
            if pre.startswith("@keyframes"):
                lines.append(pre + "{" + body + "}")
        else:
            lines.append(scope(pre, root) + "{" + body + "}")
    return "\n".join(lines)


def flatten(rules, ctx=""):
    out = []
    for pre, body in rules:
        pre = re.sub(r"\s+", " ", pre)
        if isinstance(body, list):
            out += flatten(body, (ctx + " " + pre).strip())
        elif not pre.startswith("@font-face"):
            out.append((ctx, pre, re.sub(r"\s+", " ", body)))
    return out


def emit_flat(entries, root):
    lines, open_ctx = [], ""
    for ctx, pre, body in entries:
        if ctx != open_ctx:
            if open_ctx:
                lines.append("}" * open_ctx.count("@"))
            if ctx:
                lines.append("".join(part + "{" for part in re.findall(r"@[^@]+", ctx)).replace(" {", "{"))
            open_ctx = ctx
        lines.append(pre + "{" + body + "}" if pre.startswith("@keyframes") else scope(pre, root) + "{" + body + "}")
    if open_ctx:
        lines.append("}" * open_ctx.count("@"))
    return "\n".join(lines)


def main(folder):
    folder = Path(folder)
    pages = {}
    for page in PAGES:
        html = (folder / f"B2_{page}.html").read_text(encoding="utf-8")
        css = "".join(re.findall(r"<style[^>]*>(.*?)</style>", html, re.S))
        pages[page] = flatten(parse(re.sub(r"@font-face\s*{[^}]*}", "", css)))
    # Rules identical on all four pages are written once. :is() keeps their
    # specificity equal to the page-scoped rules, so the mock-up cascade holds.
    common = set.intersection(*(set(v) for v in pages.values()))
    every = ".rv:is(" + ",".join(".pg-" + p for p in PAGES) + ")"
    out = ["/* Generated from the final B2 mock-ups by app/scripts/build_reviewer_css.py. */", FONTS,
           "/* shared by all four pages */", emit_flat([e for e in pages[PAGES[0]] if e in common], every)]
    for page in PAGES:
        out += [f"/* page: {page} */", emit_flat([e for e in pages[page] if e not in common], f".rv.pg-{page}")]
    old = DEST.read_text(encoding="utf-8") if DEST.exists() else ""
    hand = old[old.index(HAND):] if HAND in old else HAND + "\n"
    DEST.write_text("\n".join(out) + "\n" + hand, encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
