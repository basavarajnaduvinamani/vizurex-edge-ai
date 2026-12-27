"""Lot-sampling tables and the binomial maths behind the reviewer tools (T-B16).

SOURCE: MIL-STD-105E, "Sampling Procedures and Tables for Inspection by Attributes" (U.S. Department
of Defense, 10 May 1989; cancelled 1995, public domain). For single sampling, normal inspection,
General Inspection Level II, its Table I and Table II-A give the same plans as ANSI/ASQ Z1.4 and
ISO 2859-1; this file is written from MIL-STD-105E only and reproduces no ISO text.

TABLE_I: lot or batch size -> sample size code letter, General Inspection Level II.
TABLE_II_A: code letter -> (sample size n, {AQL: cell}); a cell is (Ac, Re), "down" (use the first
plan below the arrow) or "up" (use the first plan above it). Arrow resolution uses that plan's own
n, Ac and Re. If the resolved n is at least the lot size, every piece is inspected (MIL-STD-105E 9.4).

AQL columns encoded: 0.065 to 6.5. The AQL 10 column is left out on purpose: its cell for code
letter A could not be checked against a clean copy of the printed table, so no column with an
unchecked cell is shown (T-B16 rule: never guess a cell).
"""
from math import comb, exp, lgamma, log, log1p

TABLE_I = [  # (smallest lot, largest lot, code letter); level II
    (2, 8, "A"), (9, 15, "B"), (16, 25, "C"), (26, 50, "D"), (51, 90, "E"), (91, 150, "F"),
    (151, 280, "G"), (281, 500, "H"), (501, 1200, "J"), (1201, 3200, "K"), (3201, 10000, "L"),
    (10001, 35000, "M"), (35001, 150000, "N"), (150001, 500000, "P"), (500001, None, "Q"),
]

AQLS = ["0.065", "0.10", "0.15", "0.25", "0.40", "0.65", "1.0", "1.5", "2.5", "4.0", "6.5"]

# Table II-A, single sampling, normal inspection, as printed: one row per code letter, one cell per AQL
# column above ("v" = down arrow, "^" = up arrow, "Ac/Re" = plan).
_ROWS = {
    "A": (2,    "v    v    v    v    v    v    v    v    v    v    0/1"),
    "B": (3,    "v    v    v    v    v    v    v    v    v    0/1  ^"),
    "C": (5,    "v    v    v    v    v    v    v    v    0/1  ^    v"),
    "D": (8,    "v    v    v    v    v    v    v    0/1  ^    v    1/2"),
    "E": (13,   "v    v    v    v    v    v    0/1  ^    v    1/2  2/3"),
    "F": (20,   "v    v    v    v    v    0/1  ^    v    1/2  2/3  3/4"),
    "G": (32,   "v    v    v    v    0/1  ^    v    1/2  2/3  3/4  5/6"),
    "H": (50,   "v    v    v    0/1  ^    v    1/2  2/3  3/4  5/6  7/8"),
    "J": (80,   "v    v    0/1  ^    v    1/2  2/3  3/4  5/6  7/8  10/11"),
    "K": (125,  "v    0/1  ^    v    1/2  2/3  3/4  5/6  7/8  10/11 14/15"),
    "L": (200,  "0/1  ^    v    1/2  2/3  3/4  5/6  7/8  10/11 14/15 21/22"),
    "M": (315,  "^    v    1/2  2/3  3/4  5/6  7/8  10/11 14/15 21/22 ^"),
    "N": (500,  "v    1/2  2/3  3/4  5/6  7/8  10/11 14/15 21/22 ^    ^"),
    "P": (800,  "1/2  2/3  3/4  5/6  7/8  10/11 14/15 21/22 ^    ^    ^"),
    "Q": (1250, "2/3  3/4  5/6  7/8  10/11 14/15 21/22 ^    ^    ^    ^"),
    "R": (2000, "3/4  5/6  7/8  10/11 14/15 21/22 ^    ^    ^    ^    ^"),
}
LETTERS = list(_ROWS)


def _cell(text):
    if text == "v":
        return "down"
    if text == "^":
        return "up"
    ac, re_ = text.split("/")
    return (int(ac), int(re_))


TABLE_II_A = {letter: (n, dict(zip(AQLS, map(_cell, row.split())))) for letter, (n, row) in _ROWS.items()}
assert all(len(cells) == len(AQLS) for _, cells in TABLE_II_A.values())


def code_letter(lot_size):
    """Table I, General Inspection Level II."""
    lot = int(lot_size)
    if lot < 2:
        raise ValueError("lot size must be at least 2")
    for lo, hi, letter in TABLE_I:
        if lo <= lot and (hi is None or lot <= hi):
            return letter
    raise AssertionError(lot)


def plan(letter, aql):
    """Table II-A with arrows followed: dict(letter (of the plan used), n, ac, re, arrow ("", "down", "up"))."""
    aql = normal_aql(aql)
    i = LETTERS.index(letter)
    cell = TABLE_II_A[letter][1][aql]
    arrow = cell if isinstance(cell, str) else ""
    while isinstance(cell, str):
        i += 1 if cell == "down" else -1
        cell = TABLE_II_A[LETTERS[i]][1][aql]
    used = LETTERS[i]
    return dict(letter=used, n=TABLE_II_A[used][0], ac=cell[0], re=cell[1], arrow=arrow)


def normal_aql(aql):
    text = str(aql)
    for a in AQLS:
        if float(a) == float(text):
            return a
    raise ValueError(f"AQL {aql} is not an encoded column ({', '.join(AQLS)})")


def lot_plan(lot_size, aql):
    """Code letter from the lot size, then the plan; n is capped at the lot size (100% inspection)."""
    letter = code_letter(lot_size)
    p = plan(letter, aql)
    p.update(code=letter, lot=int(lot_size), full=p["n"] >= int(lot_size))
    if p["full"]:
        p["n"] = int(lot_size)
    return p


# ---- binomial maths --------------------------------------------------------

def binom_cdf(k, n, p):
    """P(X <= k), X ~ Binomial(n, p), summed exactly in log space."""
    if k < 0:
        return 0.0
    if k >= n or p <= 0:
        return 1.0
    if p >= 1:
        return 0.0
    lp, lq = log(p), log1p(-p)
    total = 0.0
    for x in range(0, k + 1):
        total += exp(lgamma(n + 1) - lgamma(x + 1) - lgamma(n - x + 1) + x * lp + (n - x) * lq)
    return min(1.0, total)


def accept_probability(p, n, ac):
    """OC curve: probability a lot with defect rate p is accepted by plan (n, Ac)."""
    return binom_cdf(ac, n, p)


def observed_rate(p, r, f):
    """Defect rate seen by an imperfect inspection: true defects caught plus good pieces flagged."""
    return p * r + (1 - p) * f


def oc_points(n, ac, r=1.0, f=0.0, top=None, steps=60):
    """[(p, P_accept)] from 0 to `top` (default: where a perfect inspection accepts under 1%)."""
    if top is None:
        top = 0.01
        while accept_probability(top, n, ac) > 0.01 and top < 1:
            top = min(1.0, top * 1.25)
    return [(top * i / steps, accept_probability(observed_rate(top * i / steps, r, f), n, ac)) for i in range(steps + 1)]


def trust_ladder(p, r, f, defects=29, good=59):
    """Evidence trust-ladder simulator: the held-out test needs `defects` of `defects` caught and 0 of `good`
    flagged. p: defect rate of the line, r: true catch rate, f: true false-alarm rate."""
    pieces = defects / p if p > 0 else float("inf")
    pass_def = r ** defects  # Binomial(defects, r): P(X = defects)
    pass_good = (1 - f) ** good  # Binomial(good, f): P(X = 0)
    joint = pass_def * pass_good
    return dict(pieces=pieces, good_seen=pieces * (1 - p) if p > 0 else float("inf"), pass_defects=pass_def,
                pass_good=pass_good, joint=joint, attempts=1 / joint if joint > 0 else float("inf"))


def exact_pmf(x, n, p):
    """Binomial P(X = x) with integer coefficients, for tests."""
    return comb(n, x) * p ** x * (1 - p) ** (n - x)


# ---- shown numbers (static/reviewer/tools.mjs formats them the same way) ---------------------

def pct(x, digits=1):
    if x != x or x in (float("inf"), float("-inf")):
        return "—"
    if 0 < x < 0.001:
        return "< 0.1%"
    return f"{x * 100:.{digits}f}%"


def count(x):
    if x == float("inf"):
        return "never"
    from math import ceil
    return f"{ceil(x - 1e-9):,}"


def times(x):
    if x == float("inf"):
        return "never passes"
    if x >= 1e6:
        return "over a million"
    return f"{x:.1f}" if x < 10 else f"{round(x):,}"


OC_BOX = dict(W=640, H=300, L=56, R=16, T=16, B=44, FS=13)
# T-B18: the phone draws its own chart (narrower, taller box) so it is at least 300 px tall with
# ticks readable at 390 px; the browser redraws both from data-box.
OC_BOX_SM = dict(W=360, H=340, L=46, R=14, T=14, B=46, FS=13)


def observed_rate_reviewed(p, r):
    """Inspector reviews every VisureX flag: false alarms are cleared, misses pass unseen (p_obs = p*r)."""
    return p * r


def oc_svg(n, ac, r, f, box=None):
    """Server-drawn OC curves (the page redraws them in the browser): SVG paths and x ticks.

    perfect: every defect seen, no false alarm (q = p).
    seen:    every VisureX flag counted as a reject, no inspector review (q = p*r + (1-p)*f).
    review:  VisureX flags, the inspector reviews each flag; false alarms cleared, misses escape (q = p*r)."""
    box = box or OC_BOX
    W, H, L, R, T, B = (box[k] for k in "WHLRTB")
    perfect = oc_points(n, ac)
    top = perfect[-1][0]
    seen = oc_points(n, ac, r, f, top)
    review = oc_points(n, ac, r, 0.0, top)

    def path(points):
        return "".join(f"{'L' if i else 'M'}{L + p / top * (W - L - R):.1f},{T + (1 - a) * (H - T - B):.1f}"
                       for i, (p, a) in enumerate(points))
    ticks = [(f"{L + (top * i / 4) / top * (W - L - R):.1f}", pct(top * i / 4, 1 if top < 0.05 else 0),
              "start" if i == 0 else "end" if i == 4 else "middle") for i in range(5)]
    ys = [(f"{T + (i / 4) * (H - T - B):.1f}", f"{T + (i / 4) * (H - T - B) + 4:.1f}", f"{100 - i * 25}%")
          for i in range(5)]
    return dict(perfect=path(perfect), seen=path(seen), review=path(review), ticks=ticks, ys=ys, top=top,
                points=perfect, seen_points=seen, review_points=review, box=box,
                data_box=",".join(str(box[k]) for k in "WHLRTB"))


def table_json():
    """The encoded tables for the browser (the same data as above, nothing re-typed)."""
    return dict(table_i=[list(r) for r in TABLE_I], aqls=AQLS, letters=LETTERS,
                rows={k: dict(n=n, cells=[list(c) if isinstance(c, tuple) else c for c in cells.values()])
                      for k, (n, cells) in TABLE_II_A.items()})
