"""Generate reviewer numbers from versioned experiment records."""
import csv
import json
import math
import re
from decimal import Decimal, localcontext
from functools import lru_cache
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "app/visurex_app/reviewer/results.json"


def auc(v):
    """AUROC display: percent with one decimal (0.940 -> 94.0%)."""
    return f"{v * 100:.1f}%"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def source_commit(path):
    return git("log", "-1", "--format=%H", "--", path)


def upper_bound(x, n):
    return cp_upper(x, n)


def lower_bound(x, n):
    """One-sided 95% Clopper-Pearson lower bound on a rate after x successes in n trials."""
    return cp_lower(x, n)


def demo_part(add, folder, prefix, stamp_id):
    """Keys for one Try-it demo pack. The screw pack keeps its unprefixed keys."""
    asset_root = ROOT / folder
    P = prefix
    samples = []
    for asset in sorted(asset_root.glob("*.json")):
        if asset.name == "calibration.json":
            continue
        sample = json.loads(asset.read_text())
        if not isinstance(sample, dict) or "image_score" not in sample:
            continue  # a manifest or notes file beside the samples
        samples.append(sample)
        stem = asset.stem
        rel = asset.relative_to(ROOT).as_posix()
        for field in ("image_score", "threshold"):
            add(f"{P}tryit.{stem}.{field}", sample[field], f"{sample[field]:.4f}",
                rel, label="exploratory")
        add(f"{P}tryit.{stem}.score", sample["image_score"], f"{sample['image_score']:.4f}", rel, label="exploratory")
        add(f"{P}tryit.{stem}.flagged", "true" if sample["flagged"] else "false", "Yes" if sample["flagged"] else "No", rel, label="exploratory")
        gap = abs(sample["image_score"] - sample["threshold"])
        add(f"{P}tryit.{stem}.gap", gap, f"{gap:.4f}", "computed:abs(image_score - threshold)", label="computed",
            commit=source_commit(rel), inputs={"file": rel})
        add(f"{P}tryit.{stem}.gap_pct", gap / sample["threshold"], f"{gap / sample['threshold'] * 100:.1f}%",
            "computed:abs(image_score - threshold) / threshold", label="computed",
            commit=source_commit(rel), inputs={"file": rel})
    if samples:
        if stamp_id is None:
            # First defective sample in file order (the page default), else the first file.
            stems = [a.stem for a in sorted(asset_root.glob("*.json")) if a.name != "calibration.json"
                     and "image_score" in json.loads(a.read_text())]
            stamp_id = next((a for a in stems if json.loads((asset_root / (a + ".json")).read_text())["defect_type"]
                             != "good"), stems[0])
        asset = asset_root / (stamp_id + ".json")
        sample = json.loads(asset.read_text())
        for field in ("k", "img_size"):
            add(f"{P}model.pack_{field}", sample[field], str(sample[field]),
                asset.relative_to(ROOT).as_posix(), label="exploratory")
        rel = asset.relative_to(ROOT).as_posix()
        add(P + "tryit.threshold", sample["threshold"], f"{sample['threshold']:.4f}", rel, label="exploratory")
        add(P + "model.pack_sha8", sample["encoder_sha8"], sample["encoder_sha8"], rel, label="exploratory")
        add(P + "model.recipe_k", sample["k"], str(sample["k"]), rel, label="exploratory")
        add(P + "model.recipe_px", sample["img_size"], str(sample["img_size"]), rel, label="exploratory")
        add(P + "model.pack_date", sample["date"][:10], sample["date"][:10], rel, label="exploratory")
        pack_commit = source_commit(rel)
        add(P + "model.pack_commit", pack_commit, pack_commit[:7], rel, label="exploratory")
        calib_path = asset_root / "calibration.json"
        calib = json.loads(calib_path.read_text()) if calib_path.is_file() else None
        crel = calib_path.relative_to(ROOT).as_posix()
        if calib is not None:
            add(P + "calib.n", len(calib["calibration"]), str(len(calib["calibration"])), crel, label="exploratory")
            add(P + "calib.rank", calib["rank"], str(calib["rank"]), crel, label="exploratory")
            add(P + "calib.alpha", calib["alpha"], f"{calib['alpha'] * 100:.0f}%", crel, label="exploratory")
            add(P + "calib.references", len(calib["references"]), str(len(calib["references"])), crel, label="exploratory")
            add(P + "calib.seed", calib["seed"], str(calib["seed"]), crel, label="exploratory")
        add(P + "samples.total", len(samples), str(len(samples)), "computed:demo_pack_counts", label="computed",
            commit=pack_commit)
        for key, value in (("samples.defects", sum(s["defect_type"] != "good" for s in samples)),
                           ("samples.caught", sum(s["flagged"] and s["defect_type"] != "good" for s in samples)),
                           ("samples.missed", sum(not s["flagged"] and s["defect_type"] != "good" for s in samples)),
                           ("samples.false_alarms", sum(s["flagged"] and s["defect_type"] == "good" for s in samples)),
                           ("samples.good", sum(s["defect_type"] == "good" for s in samples))):
            add(P + key, value, str(value), "computed:demo_pack_counts", label="computed",
                commit=source_commit(asset.relative_to(ROOT).as_posix()))
        if prefix:
            # Score-strip axis for a non-screw pack: every score and the threshold, padded by 0.01.
            points = [s["image_score"] for s in samples] + [s["threshold"] for s in samples]
            lo = math.floor(min(points) * 100 - 1) / 100
            hi = math.ceil(max(points) * 100 + 1) / 100
            for key, value in (("axis.lo", max(0.0, lo)), ("axis.hi", hi)):
                add(P + key, value, f"{value:.2f}", "computed:floor/ceil(min/max(scores, threshold) -/+ 0.01)",
                    label="computed", commit=pack_commit, inputs={"folder": folder})
            from PIL import Image
            with Image.open(asset_root / sample["original"]) as image:
                px = max(image.size)
            add(P + "image_px", px, str(px), asset_root.relative_to(ROOT).as_posix() + "/" + sample["original"],
                label="exploratory")


CATEGORY_NAMES = {"metal_nut": "metal nut"}


def mvtec_categories(add, summary, s2):
    """Per-category image AUROC of the published baseline (DINOv2 ViT-S/14, k=8)."""
    rows = [r for r in summary["category_results"]
            if (r["method"], r["k"]) == ("dinov2_vits14", "8")]
    assert len(rows) == len({r["category"] for r in rows}) == 15
    add("mvtec.n_categories", len(rows), str(len(rows)), s2, n="categories")
    for row in rows:
        value = row["image_auroc"]["mean"]
        add(f'mvtec.cat.{row["category"]}.auroc_k8', value, auc(value), s2, n="3 seeds",
            name=CATEGORY_NAMES.get(row["category"], row["category"]), group=row["group"],
            std=row["image_auroc"]["std"])


KSDD2_DIR = "experiments/2026-12-27-ksdd2"
KSDD2_DEMO = "app/visurex_app/static/demo/ksdd2"
KSDD2_JSON = "app/visurex_app/data/ksdd2_results.json"
KSDD2_CONDITIONS = ("k8", "k16", "k64", "full")
# Accepted column names in the experiment CSV (first match wins).
KSDD2_COLUMNS = {
    "condition": ("condition", "config", "k"),
    "seed": ("seed",),
    "auroc": ("auroc", "image_auroc"),
    "auroc_ci_lo": ("auroc_ci_lower95", "auroc_ci_lo", "auroc_ci95_lo", "auroc_lo", "ci_lo"),
    "auroc_ci_hi": ("auroc_ci_upper95", "auroc_ci_hi", "auroc_ci95_hi", "auroc_hi", "ci_hi"),
    "recall": ("recall", "defect_recall"),
    "recall_lb95": ("recall_lb95", "recall_lower95", "recall_cp_lb95"),
    "false_alarm_rate": ("false_alarm_rate", "fa_rate", "far"),
    "fa_ub95": ("fa_ub95", "false_alarm_ub95", "fa_upper95", "fa_cp_ub95", "far_upper95"),
    "n_good": ("n_good", "test_good", "good"),
    "n_defect": ("n_defect", "n_defective", "test_defective", "defects"),
}


def ksdd2_condition(raw):
    text = str(raw).strip().lower().replace("=", "").replace(" ", "")
    if text.startswith(("full", "all")):
        return "full"
    text = text.removeprefix("k")
    if text.isdigit() and "k" + text in KSDD2_CONDITIONS:
        return "k" + text
    raise ValueError(f"Unknown KolektorSDD2 condition {raw!r}")


def ksdd2_rows():
    """Per-condition rows from the JSON drop-in file or the experiment CSV, else None."""
    if (ROOT / KSDD2_JSON).is_file():
        data = json.loads((ROOT / KSDD2_JSON).read_text(encoding="utf-8"))
        rows = []
        for row in data["conditions"]:
            lo, hi = row["auroc_ci95"]
            rows.append(dict(row, condition=ksdd2_condition(row["condition"]), auroc_ci_lo=lo, auroc_ci_hi=hi,
                             seeds=row.get("seeds", 1)))
        return KSDD2_JSON, rows
    folder = ROOT / KSDD2_DIR
    for path in sorted(folder.glob("*.csv")) if folder.is_dir() else []:
        with path.open(encoding="utf-8") as handle:
            table = list(csv.DictReader(handle))
        if not table:
            continue
        header = set(table[0])
        columns = {k: next((c for c in names if c in header), None) for k, names in KSDD2_COLUMNS.items()}
        if not columns["auroc"]:
            continue
        missing = [k for k, c in columns.items() if c is None and k != "seed"]
        if missing:
            raise ValueError(f"{path.name}: add columns {missing} or map them in KSDD2_COLUMNS")
        groups = {}
        for row in table:
            groups.setdefault(ksdd2_condition(row[columns["condition"]]), []).append(row)
        rows = []
        for condition, group in groups.items():
            # One seed reports the whole condition: the median seed by AUROC, so CI and rates stay paired.
            group = sorted(group, key=lambda r: float(r[columns["auroc"]]))
            pick = group[(len(group) - 1) // 2]
            out = {k: float(pick[c]) for k, c in columns.items() if c and k not in ("condition", "seed")}
            out.update(condition=condition, seeds=len(group), n_good=int(out["n_good"]), n_defect=int(out["n_defect"]))
            if columns["seed"]:
                out["seed"] = pick[columns["seed"]]
            rows.append(out)
        return path.relative_to(ROOT).as_posix(), rows
    return None, None


def ksdd2(add, code_sha):
    label = "real production images (KolektorSDD2), non-commercial licence; not our partner's parts"
    source, rows = ksdd2_rows()
    if not rows:
        add("ksdd2.status", "running", "Running", "rule:T-KSDD2 dispatched; no results merged yet",
            label="rule", commit=code_sha)
        return
    add("ksdd2.status", "done", "Done", source, label="published", caveat=label)
    for row in rows:
        c = row["condition"]
        for field in ("auroc", "auroc_ci_lo", "auroc_ci_hi"):
            value = float(row[field])
            assert 0 <= value <= 1, (c, field)
            add(f"ksdd2.{c}.{field}", value, auc(value), source, n=f'{row["n_good"]} good, {row["n_defect"]} defective',
                caveat=label, seeds=row["seeds"])
        for field in ("recall", "recall_lb95", "false_alarm_rate", "fa_ub95"):
            value = float(row[field])
            assert 0 <= value <= 1, (c, field)
            add(f"ksdd2.{c}.{field}", value, f"{value*100:.1f}%", source,
                n=f'{row["n_defect" if "recall" in field else "n_good"]} test images', caveat=label, seeds=row["seeds"])
        for field in ("n_good", "n_defect", "seeds"):
            add(f"ksdd2.{c}.{field}", int(row[field]), str(int(row[field])), source, caveat=label)


# ---- Pre-registered KolektorSDD2 confirmation (PREREG da58145, runner 58ee896, result cad7b8a) ----
KCONFIRM_DIR = "experiments/2026-12-28-ksdd2-confirm"
KCONFIRM_COMMITS = (("kconfirm.prereg_commit", "da58145", "PREREG.md"),
                    ("kconfirm.run_commit", "58ee896", "confirm.py"),
                    ("kconfirm.result_commit", "cad7b8a", "result.json"))


def kconfirm(add, code_sha):
    """The one locked KolektorSDD2 run on 246 never-scored defects. Counts are re-derived from scores.csv
    and must equal result.json; the bar is the one fixed in PREREG.md before scoring."""
    result_rel, scores_rel = KCONFIRM_DIR + "/result.json", KCONFIRM_DIR + "/scores.csv"
    prereg_rel = KCONFIRM_DIR + "/PREREG.md"
    if not (ROOT / result_rel).is_file():
        return
    result = json.loads((ROOT / result_rel).read_text(encoding="utf-8"))
    with (ROOT / scores_rel).open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    threshold = float(result["threshold"])
    defects = [r for r in rows if r["label"] == "1"]
    good = [r for r in rows if r["label"] == "0"]
    for r in rows:
        assert (float(r["score"]) > threshold) == (r["flagged"] == "1"), r["image_id"]
    caught, n = sum(r["flagged"] == "1" for r in defects), len(defects)
    fa, n_good = sum(r["flagged"] == "1" for r in good), len(good)
    assert (caught, n, fa, n_good) == (result["caught"], result["n"], result["fa"], result["n_good"])
    lb, ub = lower_bound(caught, n), upper_bound(fa, n_good)
    assert abs(lb - result["lb95"]) < 1e-9 and abs(ub - result["ub95"]) < 1e-9
    # Bar fixed in PREREG.md before scoring: both must hold, one run.
    bar_caught, bar_lb, bar_fa, bar_ub = 185, 0.70, 33, 0.05
    assert lower_bound(bar_caught, n) >= bar_lb > lower_bound(bar_caught - 1, n)
    assert upper_bound(bar_fa, n_good) <= bar_ub < upper_bound(bar_fa + 1, n_good)
    passed = lb >= bar_lb and ub <= bar_ub
    assert passed == result["pass"]
    status = "pass" if passed else "miss"
    add("kconfirm.status", status, status.capitalize(), result_rel)
    add("kconfirm.caught", caught, str(caught), scores_rel, n=f"{n} never-scored defective images")
    add("kconfirm.n_defect", n, str(n), scores_rel)
    add("kconfirm.recall", caught / n, f"{caught / n * 100:.1f}%", scores_rel, n=f"{caught} of {n} caught")
    add("kconfirm.recall_lb95", lb, f"{lb * 100:.1f}%", scores_rel, n=f"{caught} of {n} caught",
        inputs={"x": caught, "n": n, "confidence": .95})
    reused = "The good images were scored in the earlier test run and their saved scores reused; not fresh."
    add("kconfirm.false_alarms", fa, str(fa), scores_rel, n=f"{n_good} good images", caveat=reused)
    add("kconfirm.n_good", n_good, str(n_good), scores_rel, caveat=reused)
    add("kconfirm.false_alarm_rate", fa / n_good, f"{fa / n_good * 100:.1f}%", scores_rel,
        n=f"{fa} of {n_good} good flagged", caveat=reused)
    add("kconfirm.fa_ub95", ub, f"{ub * 100:.1f}%", scores_rel, n=f"{fa} of {n_good} good flagged",
        inputs={"x": fa, "n": n_good, "confidence": .95}, caveat=reused)
    add("kconfirm.threshold", threshold, f"{threshold:.5f}", result_rel)
    add("kconfirm.seed", int(result["seed"]), str(result["seed"]), result_rel)
    add("kconfirm.condition", result["k"], result["k"], result_rel)
    auroc = float(result["image_auroc_secondary"])
    lo, hi = (float(v) for v in result["auroc_ci"])
    add("kconfirm.auroc", auroc, auc(auroc), result_rel, label="published",
        n=f"{n} defective, {n_good} good; secondary, not part of the bar")
    add("kconfirm.auroc_ci_lo", lo, auc(lo), result_rel)
    add("kconfirm.auroc_ci_hi", hi, auc(hi), result_rel)
    prereg_sha = git("rev-parse", "da58145")
    assert result["prereg_commit"] == prereg_sha
    for key, short, what in KCONFIRM_COMMITS:
        full = git("rev-parse", short)
        if key == "kconfirm.run_commit":
            assert result["execution_commit"] == full
        add(key, full, full[:7], f"{KCONFIRM_DIR}/{what}", label="rule", commit=full)
    add("kconfirm.bar_caught", bar_caught, str(bar_caught), prereg_rel, label="rule", commit=prereg_sha)
    add("kconfirm.bar_recall_lb", bar_lb, "70%", prereg_rel, label="rule", commit=prereg_sha)
    add("kconfirm.bar_fa", bar_fa, str(bar_fa), prereg_rel, label="rule", commit=prereg_sha)
    add("kconfirm.bar_fa_ub", bar_ub, "5%", prereg_rel, label="rule", commit=prereg_sha)
    # This bar is a progress check; the product bar stays at 90% recall (the screw pre-registered recall bar).
    add("kconfirm.product_recall", 0.90, "90%", "rule:product bar = 90% recall, as in the screw pre-registered bar",
        label="rule", commit=code_sha)


# ---- T-B17: VisA (third dataset), single-seed smoke run ----
VISA_CSV = "experiments/2026-12-27-visa/results.csv"
VISA_LABEL = "VisA (Zou et al., ECCV 2022), CC BY 4.0; single seed, not pre-registered; smoke run"
VISA_NAMES = {"candle": "Candle", "capsules": "Capsules", "cashew": "Cashew", "chewinggum": "Chewing gum",
              "fryum": "Fryum", "macaroni1": "Macaroni 1", "macaroni2": "Macaroni 2", "pcb1": "PCB 1",
              "pcb2": "PCB 2", "pcb3": "PCB 3", "pcb4": "PCB 4", "pipe_fryum": "Pipe fryum"}
# Only these numeric columns are read; device, command, commit, note and label text never leave the CSV.
VISA_COLUMNS = {
    "k": ("k",), "seed": ("seed",), "auroc": ("image_auroc", "auroc"),
    "auroc_ci_lo": ("auroc_ci_lower95", "auroc_ci_lo"), "auroc_ci_hi": ("auroc_ci_upper95", "auroc_ci_hi"),
    "caught": ("caught",), "defects": ("defects", "n_defect"), "false_alarms": ("false_alarms",),
    "good": ("good", "n_good"), "calibration_n": ("calibration_n",),
}


def _pmf(n, j, p):
    """Binomial pmf in log space, so large pooled counts do not overflow."""
    if p <= 0:
        return 1.0 if j == 0 else 0.0
    if p >= 1:
        return 1.0 if j == n else 0.0
    return math.exp(math.lgamma(n + 1) - math.lgamma(j + 1) - math.lgamma(n - j + 1)
                    + j * math.log(p) + (n - j) * math.log1p(-p))


@lru_cache(maxsize=512)
def _cp_upper_decimal(x, n, alpha="0.05"):
    """Same binomial inversion, independent of platform libm/lgamma rounding."""
    if not 0 <= x <= n or n < 1:
        raise ValueError("Clopper-Pearson needs 0 <= x <= n and n >= 1")
    if x == n:
        return Decimal(1)
    with localcontext() as context:
        context.prec = 60
        lo, hi = Decimal(0), Decimal(1)
        for _ in range(100):
            p = (lo + hi) / 2
            q = 1 - p
            term = q ** n
            cdf = term
            # Recurrence avoids both enormous integer coefficients and libm.
            for j in range(x):
                term = term * (n - j) * p / ((j + 1) * q)
                cdf += term
            if cdf > Decimal(alpha):
                lo = p
            else:
                hi = p
        return (lo + hi) / 2


def cp_lower(x, n):
    """One-sided 95% Clopper-Pearson lower bound; no experimental values rounded."""
    with localcontext() as context:
        context.prec = 60
        return float(1 - _cp_upper_decimal(n - x, n))


def cp_upper(x, n):
    """One-sided 95% Clopper-Pearson upper bound, deterministic Decimal inversion."""
    return float(_cp_upper_decimal(x, n))


def cp_two_sided(x, n):
    """Two-sided 95% Clopper-Pearson interval (each tail 2.5%), the convention of the accuracy runner."""
    return float(1 - _cp_upper_decimal(n - x, n, "0.025")), float(_cp_upper_decimal(x, n, "0.025"))


def visa(add, path=None):
    """Per-category VisA rows at k=16 (seed 0) and the macro means, from results.csv; nothing when it is absent."""
    rel = path or VISA_CSV
    file = ROOT / rel
    if not file.is_file():
        return
    with file.open(encoding="utf-8") as handle:
        table = list(csv.DictReader(handle))
    if not table:
        return
    header = set(table[0])
    cols = {k: next((c for c in names if c in header), None) for k, names in VISA_COLUMNS.items()}
    missing = [k for k, c in cols.items() if c is None and not k.startswith("auroc_ci") and k != "calibration_n"]
    if missing:
        raise ValueError(f"{rel}: add columns {missing} or map them in VISA_COLUMNS")
    by_k = {}
    for row in table:
        cat = row["category"].strip().lower()
        if cat not in VISA_NAMES:
            raise ValueError(f"Unknown VisA category {cat!r}")
        k = int(float(row[cols["k"]]))
        if k in by_k.setdefault(cat, {}):
            raise ValueError(f"Duplicate VisA row {cat} k={k}")
        by_k[cat][k] = row
    cats = sorted(c for c in by_k if 16 in by_k[c])
    if not cats:
        return
    seeds = {int(float(by_k[c][16][cols["seed"]])) for c in cats}
    add("visa.status", "done", "Smoke run", rel, caveat=VISA_LABEL, label="exploratory")
    add("visa.n_categories", len(cats), str(len(cats)), rel, n="categories", label="exploratory", caveat=VISA_LABEL)
    add("visa.seeds", len(seeds), str(len(seeds)), rel, label="exploratory", caveat=VISA_LABEL)
    add("visa.seed", min(seeds), str(min(seeds)), rel, label="exploratory", caveat=VISA_LABEL)
    totals = dict(caught=0, defects=0, false_alarms=0, good=0)
    for cat in cats:
        row, P = by_k[cat][16], f"visa.cat.{cat}."
        num = {k: float(row[c]) for k, c in cols.items() if c and str(row[c]).strip() != ""}
        counts = {k: int(num[k]) for k in totals}
        assert counts["caught"] <= counts["defects"] and counts["false_alarms"] <= counts["good"], cat
        n = f'{counts["good"]} good, {counts["defects"]} defective'
        meta = dict(label="exploratory", caveat=VISA_LABEL)
        for field in ("auroc", "auroc_ci_lo", "auroc_ci_hi"):
            if field in num:
                assert 0 <= num[field] <= 1, (cat, field)
                add(P + field, num[field], auc(num[field]), rel, n=n, name=VISA_NAMES[cat], **meta)
        for field, value in counts.items():
            totals[field] += value
            add(P + field, value, str(value), rel, **meta)
        recall, fa = counts["caught"] / counts["defects"], counts["false_alarms"] / counts["good"]
        lb, ub = cp_lower(counts["caught"], counts["defects"]), cp_upper(counts["false_alarms"], counts["good"])
        add(P + "recall", recall, f"{recall * 100:.1f}%", rel, n=f'{counts["defects"]} defective', **meta)
        add(P + "recall_lb95", lb, f"{lb * 100:.1f}%", rel, n=f'{counts["defects"]} defective', **meta)
        add(P + "fa_rate", fa, f"{fa * 100:.1f}%", rel, n=f'{counts["good"]} good', **meta)
        add(P + "fa_ub95", ub, f"{ub * 100:.1f}%", rel, n=f'{counts["good"]} good', **meta)
        if 8 in by_k[cat]:
            v = float(by_k[cat][8][cols["auroc"]])
            add(P + "auroc_k8", v, auc(v), rel, n=n, name=VISA_NAMES[cat], **meta)
    meta = dict(label="exploratory", caveat=VISA_LABEL)
    macro = sum(float(by_k[c][16][cols["auroc"]]) for c in cats) / len(cats)
    add("visa.macro_auroc_k16", macro, auc(macro), rel, n=f"{len(cats)} categories, 1 seed", **meta)
    if all(8 in by_k[c] for c in cats):
        m8 = sum(float(by_k[c][8][cols["auroc"]]) for c in cats) / len(cats)
        add("visa.macro_auroc_k8", m8, auc(m8), rel, n=f"{len(cats)} categories, 1 seed", **meta)
    ranked = sorted(cats, key=lambda c: (float(by_k[c][16][cols["auroc"]]), c))
    add("visa.hardest", ranked[0], VISA_NAMES[ranked[0]], rel, **meta)
    add("visa.easiest", ranked[-1], VISA_NAMES[ranked[-1]], rel, **meta)
    for field, value in totals.items():
        add("visa.k16." + field, value, str(value), rel, n=f"pooled over {len(cats)} categories", **meta)
    recall, fa = totals["caught"] / totals["defects"], totals["false_alarms"] / totals["good"]
    lb, ub = cp_lower(totals["caught"], totals["defects"]), cp_upper(totals["false_alarms"], totals["good"])
    add("visa.k16.recall", recall, f"{recall * 100:.1f}%", rel, n=f'{totals["defects"]} defective, pooled', **meta)
    add("visa.k16.recall_lb95", lb, f"{lb * 100:.1f}%", rel, n=f'{totals["defects"]} defective, pooled', **meta)
    add("visa.k16.fa_rate", fa, f"{fa * 100:.1f}%", rel, n=f'{totals["good"]} good, pooled', **meta)
    add("visa.k16.fa_ub95", ub, f"{ub * 100:.1f}%", rel, n=f'{totals["good"]} good, pooled', **meta)


# ---- Accuracy v2: the pre-registered rebuild (frozen config, one scoring run per dataset) ----
# Format: phaseB_schema.json (T-ACC). Seed 0 is the product reference seed: its counts drive recall and
# false alarms at the frozen threshold; AUROC is the mean over seeds.
ACC2_JSON = "experiments/2026-12-28-accuracy/results/phaseB_results.json"
ACC2_DATASETS = {"visa_report": "VisA (held-out half)", "mvtec_ad": "MVTec AD", "ksdd2": "KolektorSDD2",
                 "mvtec_ad2_partial": "MVTec AD 2 (partial)"}
ACC2_ALIASES = {"visa": "visa_report", "visa_report": "visa_report", "mvtec": "mvtec_ad", "mvtec_ad": "mvtec_ad",
                "ksdd2": "ksdd2", "kolektorsdd2": "ksdd2", "mvtec_ad2": "mvtec_ad2_partial",
                "mvtec_ad2_partial": "mvtec_ad2_partial", "ad2": "mvtec_ad2_partial"}
ACC2_LABELS = ("CONFIRM", "DEVELOPMENT", "PARTIAL")
ACC2_CAVEATS = {
    "visa_report": "Config tuned on the VisA tune split, then frozen; scored once on the separate VisA held-out half (the report split).",
    "mvtec_ad": "MVTec AD test images were already seen in earlier sweeps: development data, not proof.",
    "ksdd2": "KolektorSDD2 test images were already seen in earlier runs: development data, not proof.",
    "mvtec_ad2_partial": "Part of MVTec AD 2 only, scored locally; not the blind MVTec server score.",
}
ACC2_TOL = 5e-4  # file rates and bounds may be rounded to 3 decimals; anything further off fails the build
ACC2_PRED = {"auroc": ("macro_image_auroc", "macro_auroc", "image_auroc", "auroc"), "recall": ("recall",),
             "fa": ("fa", "false_alarm_rate", "fa_rate")}


def _pick(row, names):
    return next((row[n] for n in names if isinstance(row, dict) and row.get(n) is not None), None)


def _rate(value, what):
    value = float(value)
    if not 0 <= value <= 1:
        raise ValueError(f"accuracy v2: {what} = {value} is not a rate in [0, 1]")
    return value


def _mean(obj):
    """The mean of a {mean, per_seed} object, or a bare number; None when absent."""
    value = _pick(obj, ("mean", "value")) if isinstance(obj, dict) else obj
    return None if value is None else float(value)


def _seed_values(per_seed):
    """[(seed, value)] from a per-seed list of numbers or {seed, value} rows."""
    rows = []
    for i, r in enumerate(per_seed or []):
        rows.append((int(r.get("seed", i)), float(r["value"])) if isinstance(r, dict) else (i, float(r)))
    return rows


def _seeded_rate(obj, n, what):
    """Seed-0 count out of n from a {per_seed: [{seed, value, count, n, cp95}], mean} rate. Every seed's count,
    rate and two-sided 95% Clopper-Pearson interval are checked against each other."""
    seeds = obj.get("per_seed") or []
    if not seeds:
        raise ValueError(f"accuracy v2: {what} has no per_seed rows")
    for r in seeds:
        x, m = int(r["count"]), int(r.get("n", n))
        if m != n or not 0 <= x <= n:
            raise ValueError(f"accuracy v2: {what} seed {r.get('seed')} count {x} of {m}, expected n = {n}")
        if r.get("value") is not None and abs(float(r["value"]) - x / n) > ACC2_TOL:
            raise ValueError(f"accuracy v2: {what} seed {r.get('seed')} value {r['value']} != {x}/{n}")
        if r.get("cp95") is not None:
            lo, hi = (float(v) for v in r["cp95"])
            want = cp_two_sided(x, n)
            if abs(lo - want[0]) > ACC2_TOL or abs(hi - want[1]) > ACC2_TOL:
                raise ValueError(f"accuracy v2: {what} seed {r.get('seed')} cp95 {r['cp95']} != recomputed {want}")
    mean = sum(int(r["count"]) / n for r in seeds) / len(seeds)
    if obj.get("mean") is not None and abs(float(obj["mean"]) - mean) > ACC2_TOL:
        raise ValueError(f"accuracy v2: {what} mean {obj['mean']} != mean of seeds {mean:.6f}")
    seed0 = next((r for r in seeds if int(r.get("seed", -1)) == 0), seeds[0])
    return int(seed0["count"]), len(seeds)


def _category(row, what):
    """One category row of the schema, checked; returns the numbers the site shows."""
    n_def, n_good = int(row["n_defect"]), int(row["n_good"])
    if n_def < 1 or n_good < 1:
        raise ValueError(f"accuracy v2: {what} needs n_defect and n_good >= 1")
    auroc = row["image_auroc"]
    mean = _rate(_mean(auroc), what + " image AUROC")
    if isinstance(auroc, dict) and auroc.get("per_seed"):
        seeds = _seed_values(auroc["per_seed"])
        if abs(sum(v for _, v in seeds) / len(seeds) - mean) > ACC2_TOL:
            raise ValueError(f"accuracy v2: {what} image AUROC mean {mean} != mean of its seeds")
    caught, n_seeds = _seeded_rate(row["recall_at_threshold"], n_def, what + " recall")
    fa, _ = _seeded_rate(row["fa"], n_good, what + " false alarms")
    out = dict(n_defect=n_def, n_good=n_good, image_auroc=mean, caught=caught, false_alarms=fa, seeds=n_seeds)
    if isinstance(auroc, dict) and auroc.get("std_ddof1") is not None:
        out["image_auroc_std"] = float(auroc["std_ddof1"])
    for field in ("oracle_recall_at_5fa", "pixel_auroc", "aupro"):
        value = _mean(row.get(field))
        if value is not None:
            out[field] = _rate(value, f"{what} {field}")
    return out


def _pred(raw):
    """A prediction as written before the run: a number or a [lo, hi] range; None when unreadable."""
    if isinstance(raw, dict):
        point = _pick(raw, ("point", "value", "expected"))
        lo, hi = _pick(raw, ("lo", "low", "min")), _pick(raw, ("hi", "high", "max"))
        raw = point if point is not None and lo is None else ([lo, hi] if lo is not None and hi is not None else None)
    if isinstance(raw, (list, tuple)) and len(raw) == 2:
        return [float(raw[0]), float(raw[1])]
    return float(raw) if isinstance(raw, (int, float)) and not isinstance(raw, bool) else None


def _pooled(given, x, n, what):
    """A pooled seed-0 figure in the file (a rate or a {count, n, value} row) must equal the categories' sum."""
    if given is None:
        return
    count, m = (_pick(given, ("count",)), _pick(given, ("n",))) if isinstance(given, dict) else (None, None)
    if count is not None and (int(count), int(m if m is not None else n)) != (x, n):
        raise ValueError(f"accuracy v2: {what} {count}/{m} != pooled categories {x}/{n}")
    value = _mean(given) if isinstance(given, dict) else float(given)
    if value is not None and abs(value - x / n) > ACC2_TOL:
        raise ValueError(f"accuracy v2: {what} {value} != pooled categories {x}/{n}")


def _label(ds, d):
    text, status = str(ds.get("label", "")).upper(), str(ds.get("status", "")).upper()
    label = next((lab for lab in ACC2_LABELS if lab[:3] in text), None)
    if label is None and d == "visa_report" and "REPORT HALF" in text and "NOT USED FOR SELECTION" in text:
        label = "CONFIRM"  # held-out half, never used to pick settings (older baselines saw it; caveat shown)
    if status == "PARTIAL" or d == "mvtec_ad2_partial":
        label = "PARTIAL"
    if label is None:
        raise ValueError(f"accuracy v2: {d} label {ds.get('label')!r} is not CONFIRM, DEVELOPMENT or PARTIAL")
    return label


def accuracy_v2(add, code_sha=None, path=None):
    """Accuracy v2 results from phaseB_results.json; nothing at all when the file is absent. Every count is
    re-derived, every Clopper-Pearson interval and macro AUROC recomputed, and a mismatch fails the build."""
    rel = path or ACC2_JSON
    if not (ROOT / rel).is_file():
        return
    data = json.loads((ROOT / rel).read_text(encoding="utf-8"))
    raw = data.get("datasets") or {}
    unknown = sorted(k for k in raw if k.lower() not in ACC2_ALIASES)
    if unknown or not raw:
        raise ValueError(f"accuracy v2: unknown or no datasets {unknown}; map them in ACC2_ALIASES")
    datasets = {ACC2_ALIASES[k.lower()]: v for k, v in raw.items() if str(v.get("status", "")).upper() != "NOT_RUN"}
    if not datasets:
        return
    pct = lambda v: f"{v * 100:.1f}%"
    add("acc2.status", "done", "Done", rel, label="published")
    for key, names in (("config_sha", ("config_sha256", "config_sha")), ("freeze_commit", ("freeze_commit",)),
                       ("run_commit", ("code_commit", "run_commit"))):
        value = _pick(data, names)
        if value is None:
            continue
        if not re.fullmatch(r"[0-9a-f]{7,64}", str(value)):
            raise ValueError(f"accuracy v2: {key} {value!r} is not a hex hash")
        add(f"acc2.{key}", value, value[:12] if key == "config_sha" else value[:7], rel, label="rule")
    for key, names in (("pass_rule", ("headline_rule", "pass_rule")), ("oracle_note", ("oracle_note",))):
        if isinstance(_pick(data, names), str):
            add(f"acc2.{key}", _pick(data, names), _pick(data, names), rel, label="rule")
    predictions = data.get("predictions") if isinstance(data.get("predictions"), dict) else {}
    for d in (d for d in ACC2_DATASETS if d in datasets):
        ds, P = datasets[d], f"acc2.{d}."
        label = _label(ds, d)
        meta = dict(label=label.lower() if label != "CONFIRM" else "published", caveat=ACC2_CAVEATS[d])
        cats = sorted((ds.get("categories") or {}).items())
        if not cats:
            raise ValueError(f"accuracy v2: {d} has no categories")
        add(P + "label", label, label, rel, name=ACC2_DATASETS[d], **meta)
        add(P + "n_categories", len(cats), str(len(cats)), rel, **meta)
        missing = ds.get("categories_missing") or []
        if missing:
            add(P + "n_missing", len(missing), str(len(missing)), rel, n="categories not run", **meta)
        totals = dict(caught=0, n_defect=0, false_alarms=0, n_good=0)
        aurocs, seeds = [], set()
        for cat, row in cats:
            if not re.fullmatch(r"[a-z0-9_]+", cat):
                raise ValueError(f"accuracy v2: category name {cat!r}")
            C, what = f"{P}cat.{cat}.", f"{d}/{cat}"
            r = _category(row, what)
            caught, n_def, fa, n_good = r["caught"], r["n_defect"], r["false_alarms"], r["n_good"]
            lb, ub = cp_lower(caught, n_def), cp_upper(fa, n_good)
            aurocs.append(r["image_auroc"])
            seeds.add(r["seeds"])
            name = VISA_NAMES.get(cat) or ("Surface" if cat == "ksdd2" else cat.replace("_", " ").capitalize())
            n = f"{n_good} good, {n_def} defective"
            add(C + "image_auroc", r["image_auroc"], auc(r["image_auroc"]), rel, n=n + f', mean of {r["seeds"]} seeds',
                name=name, **meta)
            for field in ("caught", "n_defect", "false_alarms", "n_good"):
                totals[field] += r[field]
                add(C + field, r[field], str(r[field]), rel, n="seed 0", **meta)
            add(C + "missed", n_def - caught, str(n_def - caught), rel, n=f"of {n_def} defective, seed 0", **meta)
            add(C + "recall", caught / n_def, pct(caught / n_def), rel, n=f"{caught} of {n_def} caught, seed 0", **meta)
            if (d, cat) == ("mvtec_ad", "screw"):
                tenths = round(caught / n_def * 10)
                add("acc2.screw_in10", f"{tenths} in 10", f"{tenths} in 10",
                    f"computed:{C}recall ({caught} of {n_def} caught, seed 0) rounded to the nearest tenth",
                    label="computed", commit=code_sha)
            add(C + "recall_lb95", lb, pct(lb), rel, n=f"{caught} of {n_def} caught, seed 0",
                inputs={"x": caught, "n": n_def, "confidence": .95}, **meta)
            add(C + "fa_rate", fa / n_good, pct(fa / n_good), rel, n=f"{fa} of {n_good} good flagged, seed 0", **meta)
            add(C + "fa_ub95", ub, pct(ub), rel, n=f"{fa} of {n_good} good flagged, seed 0",
                inputs={"x": fa, "n": n_good, "confidence": .95}, **meta)
            if "oracle_recall_at_5fa" in r:
                add(C + "oracle_recall_at_5fa", r["oracle_recall_at_5fa"], pct(r["oracle_recall_at_5fa"]), rel,
                    label="oracle", n="mean over seeds",
                    caveat="ORACLE: threshold chosen on the test set at 5% false alarms; not a deployment threshold.")
            for field in ("pixel_auroc", "aupro"):
                if field in r:
                    add(C + field, r[field], auc(r[field]), rel, n="mean over seeds", **meta)
        macro_raw = ds.get("macro") or {}
        macro = sum(aurocs) / len(aurocs)
        given = _pick(macro_raw, ("image_auroc_mean",)) or _pick(ds, ("macro_image_auroc", "macro_auroc"))
        if given is not None and abs(float(given) - macro) > ACC2_TOL:
            raise ValueError(f"accuracy v2: {d} macro image AUROC {given} != recomputed mean {macro:.6f}")
        if macro_raw.get("n_categories") is not None and int(macro_raw["n_categories"]) != len(cats):
            raise ValueError(f"accuracy v2: {d} macro n_categories {macro_raw['n_categories']} != {len(cats)}")
        add(P + "macro_auroc", macro, auc(macro), rel, n=f"mean of {len(cats)} categories", **meta)
        add(P + "seeds", max(seeds), str(max(seeds)), rel, **meta)
        for field, value in totals.items():
            add(P + field, value, str(value), rel, n=f"pooled over {len(cats)} categories, seed 0", **meta)
        x, nd, f, ng = totals["caught"], totals["n_defect"], totals["false_alarms"], totals["n_good"]
        _pooled(macro_raw.get("pooled_recall_seed0"), x, nd, f"{d} pooled_recall_seed0")
        _pooled(macro_raw.get("pooled_fa_seed0"), f, ng, f"{d} pooled_fa_seed0")
        lb, ub = cp_lower(x, nd), cp_upper(f, ng)
        add(P + "recall", x / nd, pct(x / nd), rel, n=f"{x} of {nd} caught, pooled, seed 0", **meta)
        add(P + "recall_lb95", lb, pct(lb), rel, n=f"{x} of {nd} caught, pooled, seed 0",
            inputs={"x": x, "n": nd, "confidence": .95}, **meta)
        add(P + "fa_rate", f / ng, pct(f / ng), rel, n=f"{f} of {ng} good flagged, pooled, seed 0", **meta)
        add(P + "fa_ub95", ub, pct(ub), rel, n=f"{f} of {ng} good flagged, pooled, seed 0",
            inputs={"x": f, "n": ng, "confidence": .95}, **meta)
        if isinstance(macro_raw.get("pooled_claim_allowed"), bool):
            allowed = macro_raw["pooled_claim_allowed"]
            add(P + "claim_allowed", "yes" if allowed else "no", "yes" if allowed else "not yet", rel, **meta)
        actual = {"auroc": macro, "recall": x / nd, "fa": f / ng}
        pred = predictions.get(d) if isinstance(predictions.get(d), dict) else {}
        for metric, names in ACC2_PRED.items():
            value = _pred(_pick(pred, names))
            if value is None:
                continue
            fmt = auc if metric == "auroc" else pct
            shown = f"{fmt(value[0])}–{fmt(value[1])}" if isinstance(value, list) else fmt(value)
            extra = {}
            if isinstance(value, list):
                extra["within"] = "yes" if min(value) <= actual[metric] <= max(value) else "no"
            add(P + "pred_" + metric, value, shown, rel, label="rule", **extra)
    # Product claim rule: a 90% recall claim needs about 300 defects (281 or more caught) per claim.
    assert lower_bound(281, 300) >= .90
    rule = "rule:ACCURACY_PLAN honesty protocol: a 90% recall claim needs about 300 defects, 281 or more caught"
    add("acc2.claim_defects", 300, "300", rule, label="rule", commit=code_sha)
    add("acc2.claim_caught", 281, "281", rule, label="rule", commit=code_sha)
    add("acc2.claim_recall", .90, "90%", rule, label="rule", commit=code_sha)


# ---- What we tested: one place that counts every scored image (Results, "What we tested") ----
ACC2_CONFIG = "experiments/2026-12-28-accuracy/CONFIG.json"
TESTED_SETS = ("visa_report", "mvtec_ad", "ksdd2")


BACKBONE_NAMES = {"dinov2_vits14": "DINOv2 ViT-S/14"}


def acc2_settings(add, cfg):
    """acc2.cfg.*: the frozen Model v2 settings exactly as CONFIG.json records them (for /model#how).
    Only fields CONFIG.json states are added; nothing is filled in from other runs."""
    kw = dict(label="rule")

    def put(key, value, display, n=""):
        add("acc2.cfg." + key, value, display, ACC2_CONFIG, n=n, **kw)

    if cfg.get("backbone") in BACKBONE_NAMES:
        put("backbone", cfg["backbone"], BACKBONE_NAMES[cfg["backbone"]], n="frozen encoder")
    if isinstance(cfg.get("res"), int):
        put("res", cfg["res"], str(cfg["res"]), n="input resolution, px")
    overrides = {c: o["res"] for c, o in (cfg.get("overrides") or {}).get("visa", {}).items() if "res" in o}
    if overrides:
        hi = set(overrides.values())
        assert len(hi) == 1, overrides
        hi = hi.pop()
        put("res_override", hi, str(hi), n="input resolution for the listed VisA categories, px")
        put("res_override_n", len(overrides), str(len(overrides)), n="VisA categories at the higher resolution")
        put("res_override_cats", sorted(overrides), ", ".join(sorted(overrides)))
    if isinstance(cfg.get("layers"), str):
        put("layers", cfg["layers"], cfg["layers"], n="encoder layer used for patch features")
    if isinstance(cfg.get("rot"), int):
        put("rot", cfg["rot"], str(cfg["rot"]), n="reference rotation setting, degrees")
    if isinstance(cfg.get("fp16"), bool):
        put("precision", "fp16" if cfg["fp16"] else "fp32", "FP16" if cfg["fp16"] else "FP32")
    if isinstance(cfg.get("coreset"), int):
        put("coreset", cfg["coreset"], str(cfg["coreset"]), n="coreset setting (0 = every reference patch kept)")
    if isinstance(cfg.get("mask"), str):
        put("mask", cfg["mask"], cfg["mask"], n="background mask setting")
    if isinstance(cfg.get("pct"), (int, float)):
        put("pct", cfg["pct"], f'{cfg["pct"]:.0f}', n="threshold percentile of good-image scores")
    if isinstance(cfg.get("pixel_side"), int):
        put("pixel_side", cfg["pixel_side"], str(cfg["pixel_side"]), n="side of the pixel-metric grid, px")
    if isinstance(cfg.get("weights"), str):
        put("weights", cfg["weights"], cfg["weights"])
    if isinstance(cfg.get("dinov2_source_commit"), str):
        put("dinov2_commit", cfg["dinov2_source_commit"], cfg["dinov2_source_commit"][:7])
    if isinstance(cfg.get("weight_sha256"), str):
        put("weight_sha8", cfg["weight_sha256"], cfg["weight_sha256"][:8])
    if isinstance(cfg.get("product_reference_seed"), int):
        put("product_seed", cfg["product_reference_seed"], str(cfg["product_reference_seed"]))
    calib = cfg.get("calibration") or ""
    m = re.search(r"(\d+)% of remaining", calib)
    if m:
        put("calib_frac", int(m.group(1)) / 100, m.group(1) + "%",
            n="share of the remaining good training images held out to set the threshold")


ACC2_PREDICTIONS = "experiments/2026-12-28-accuracy/PREDICTIONS.md"


def acc2_predictions(add):
    """The VisA held-out macro AUROC written down before the held-out half was scored (PREDICTIONS.md)."""
    file = ROOT / ACC2_PREDICTIONS
    if not file.is_file():
        return
    m = re.search(r"VisA H macro point prior: ([0-9.]+)", file.read_text(encoding="utf-8"))
    if m:
        value = float(m.group(1))
        add("acc2.pred.visa_h_auroc", value, auc(value), ACC2_PREDICTIONS, label="rule",
            n="VisA held-out macro image AUROC expected before scoring (tune-half result, with selection optimism)")


def tested(add, values, code_sha=None):
    """tested.* totals over the Model v2 datasets, plus the frozen config's reference count and latency gate.
    Every total is a sum of keys already in results.json; nothing is shown when Model v2 is not merged."""
    cfg_path = ROOT / ACC2_CONFIG
    if cfg_path.is_file() and "acc2.status" in values:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        if isinstance(cfg.get("k"), int):
            add("acc2.k", cfg["k"], str(cfg["k"]), ACC2_CONFIG, label="rule", n="good reference images per category, per seed")
        if isinstance(cfg.get("seeds"), list):
            add("acc2.config_seeds", len(cfg["seeds"]), str(len(cfg["seeds"])), ACC2_CONFIG, label="rule")
        if isinstance(cfg.get("p95_ms"), (int, float)) and isinstance(cfg.get("latency_n"), int):
            add("acc2.latency_p95_ms", cfg["p95_ms"], f'{cfg["p95_ms"]:.0f}', ACC2_CONFIG, label="development",
                n=f'p95 over {cfg["latency_n"]} timed runs, development laptop')
            add("acc2.latency_n", cfg["latency_n"], str(cfg["latency_n"]), ACC2_CONFIG, label="development")
        if isinstance(cfg.get("latency_bar_ms"), (int, float)):
            add("acc2.latency_bar_ms", cfg["latency_bar_ms"], f'{cfg["latency_bar_ms"]:,.0f}', ACC2_CONFIG, label="rule")
        acc2_settings(add, cfg)
        acc2_predictions(add)
    sets = [d for d in TESTED_SETS if f"acc2.{d}.n_good" in values]
    if not sets:
        return
    total = {f: sum(values[f"acc2.{d}.{f}"]["value"] for d in sets) for f in ("n_categories", "n_good", "n_defect")}
    seeds = min(values[f"acc2.{d}.seeds"]["value"] for d in sets)
    images = total["n_good"] + total["n_defect"]
    names = " + ".join(sets)
    kw = dict(label="computed", commit=code_sha)
    add("tested.n_datasets", len(sets), str(len(sets)), f"computed:count of frozen-run datasets ({names})", **kw)
    add("tested.n_categories", total["n_categories"], str(total["n_categories"]),
        f"computed:sum of n_categories over the frozen-run datasets ({names})", **kw)
    add("tested.n_good", total["n_good"], str(total["n_good"]), f"computed:sum of n_good over the frozen-run datasets ({names})", **kw)
    add("tested.n_defect", total["n_defect"], str(total["n_defect"]),
        f"computed:sum of n_defect over the frozen-run datasets ({names})", **kw)
    add("tested.images", images, str(images), f"computed:tested.n_good + tested.n_defect ({names})", **kw)
    add("tested.seeds", seeds, str(seeds), f"computed:fewest seeds over {names}", **kw)
    add("tested.image_scores", images * seeds, str(images * seeds),
        "computed:tested.images x tested.seeds (every test image scored once per seed)", **kw)
    if "acc2.k" in values:
        refs = values["acc2.k"]["value"] * total["n_categories"]
        add("tested.references", refs, str(refs), "computed:k (frozen config) x tested.n_categories (per seed)", **kw)
    if "kconfirm.n_defect" in values:
        # The pre-registered KolektorSDD2 check scored defects that no earlier run had scored; its good images
        # are the KolektorSDD2 test normals already counted above, so only the defects are new.
        distinct = images + values["kconfirm.n_defect"]["value"]
        add("tested.distinct_images", distinct, str(distinct),
            "computed:tested.images + kconfirm.n_defect (never-scored KolektorSDD2 defects; its good images are "
            "the KolektorSDD2 test normals already counted)", **kw)


# ---- T-EXTRA A+B: bootstrap intervals on the Model v2 macro AUROCs, MVTec AD recall per defect type ----
EXTRA_DIR = "experiments/2026-12-28-accuracy/results/extra"
EXTRA_AB = EXTRA_DIR + "/bootstrap_defect_types.json"
EXTRA_CPU = EXTRA_DIR + "/cpu_latency.json"
EXTRA_FEWSHOT = EXTRA_DIR + "/fewshot.json"
MVTEC_NAMES = {"metal_nut": "Metal nut"}


def recall_display(value):
    """Whole percent, except a rate just under 1 keeps a decimal so it never reads as 100%."""
    shown = f"{value * 100:.0f}%"
    return f"{value * 100:.1f}%" if shown == "100%" and value < 1 else shown


def extra_ab(add, values, path=None):
    """acc2.<d>.ci95_lo/hi from the stratified bootstrap and defects.* per MVTec AD defect type.
    The bootstrap macro must equal the Model v2 macro already in results.json; counts are computed here."""
    rel = path or EXTRA_AB
    if not (ROOT / rel).is_file() or "acc2.status" not in values:
        return
    data = json.loads((ROOT / rel).read_text(encoding="utf-8"))
    commit = source_commit(rel)
    for name, ds in sorted((data.get("datasets") or {}).items()):
        d = ACC2_ALIASES.get(name.lower())
        if d is None or f"acc2.{d}.macro_auroc" not in values:
            continue
        macro = values[f"acc2.{d}.macro_auroc"]
        if abs(float(ds["macro_auroc"]) - macro["value"]) > ACC2_TOL:
            raise ValueError(f"bootstrap: {name} macro {ds['macro_auroc']} != Model v2 macro {macro['value']}")
        lo, hi = (float(v) for v in ds["macro_ci95"])
        assert 0 <= lo <= macro["value"] <= hi <= 1, name
        meta = dict(label=macro["label"], n="95% bootstrap percentile interval, 2,000 stratified resamples")
        # Lower end in percent points, shown without its % sign ("92.7–95.2%"); upper end as a percent.
        add(f"acc2.{d}.ci95_lo", lo * 100, f"{lo * 100:.1f}", rel, unit="percent points", **meta)
        add(f"acc2.{d}.ci95_hi", hi, auc(hi), rel, **meta)
    types = data.get("defect_types") or {}
    if not types or "acc2.mvtec_ad.n_defect" not in values:
        return
    rows = []
    for cat, by_type in sorted(types.items()):
        for kind, row in sorted(by_type.items()):
            if not re.fullmatch(r"[a-z0-9_]+", cat + kind):
                raise ValueError(f"defect type name {cat}/{kind}")
            n, recall = int(row["n"]), float(row["recall_mean_seeds"])
            assert n >= 1 and 0 <= recall <= 1 and 0 <= int(row["caught_seed0"]) <= n, (cat, kind)
            rows.append((cat, kind, n, recall))
            P = f"defects.type.{cat}.{kind}."
            cname = MVTEC_NAMES.get(cat, cat.replace("_", " ").capitalize())
            meta = dict(label="development", caveat=ACC2_CAVEATS["mvtec_ad"], cat_name=cname,
                        name=kind.replace("_", " "))
            add(P + "n", n, str(n), rel, n="defective test images of this type", **meta)
            add(P + "recall", recall, recall_display(recall), rel, n=f"of {n} caught, mean over 3 seeds", **meta)
    total = sum(r[2] for r in rows)
    if total != values["acc2.mvtec_ad.n_defect"]["value"]:
        raise ValueError(f"defect types: {total} defects != Model v2 MVTec AD n_defect")
    kw = dict(label="computed", commit=commit, inputs={"file": rel})
    full = sum(r[3] == 1 for r in rows)
    ninety = sum(r[3] >= .9 for r in rows)
    add("defects.n_types", len(rows), str(len(rows)), "computed:count of MVTec AD defect types in defect_types", **kw)
    add("defects.n_defects", total, f"{total:,}", "computed:sum of n over MVTec AD defect types", **kw)
    add("defects.n_full", full, str(full),
        "computed:defect types with recall_mean_seeds = 1 (every defect caught on every seed)", **kw)
    add("defects.n_90", ninety, str(ninety), "computed:defect types with recall_mean_seeds >= 0.90", **kw)
    order = sorted(rows, key=lambda r: (r[3], r[0], r[1]))
    for rank, (cat, kind, _, _) in enumerate(order[:3], 1):
        add(f"defects.hardest_{rank}", f"{cat}.{kind}", kind.replace("_", " "),
            "computed:defect types ordered by recall_mean_seeds, lowest first", **kw)


def extra_cpu(add, path=None):
    """cpulat.*: CPU-only scoring latency, only when cpu_latency.json is present."""
    rel = path or EXTRA_CPU
    if not (ROOT / rel).is_file():
        return
    data = json.loads((ROOT / rel).read_text(encoding="utf-8"))
    meta = dict(label="development", caveat="Development laptop CPU, scoring only, not end-to-end capture.")
    n = int(data["n_timed"])
    for field in ("p50_ms", "p95_ms", "bar_ms"):
        if field in data:
            value = float(data[field])
            add("cpulat." + field, value, f"{value:,.0f}", rel, n=f"{n} timed runs", **meta)
    add("cpulat.n_timed", n, f"{n:,}" if n >= 1000 else str(n), rel, **meta)
    add("cpulat.hardware", str(data["hardware"]), str(data["hardware"]), rel, **meta)


FEWSHOT_KS = (1, 4, 8, 16)


def _fewshot_value(obj):
    if isinstance(obj, dict):
        obj = _pick(obj, ("image_auroc", "image_auroc_mean", "auroc", "mean"))
    if obj is None:
        return None
    value = float(obj)
    if not 0 <= value <= 1:
        raise ValueError(f"few-shot AUROC {value} is not in 0..1")
    return value


def extra_fewshot(add, values, path=None):
    """fewshot.<d>.k<k>: macro image AUROC per number of good references, only when fewshot.json is present.
    k=16 is the frozen Model v2 run itself (acc2.<d>.macro_auroc), not re-read here."""
    rel = path or EXTRA_FEWSHOT
    if not (ROOT / rel).is_file():
        return
    data = json.loads((ROOT / rel).read_text(encoding="utf-8"))
    if isinstance(data.get("rows"), list):
        # T-EXTRA D layout: MVTec AD rows (category, k, image_auroc); k=16 rows are the frozen seed-0 values.
        cats = {}
        for r in data["rows"]:
            if r.get("status") in ("DONE", "EXISTING") and r.get("image_auroc") is not None:
                cats.setdefault(r["category"], {})[str(r["k"])] = r["image_auroc"]
        data = {"dataset": data.get("dataset", "mvtec"), "macro": data.get("macro") or {}, "categories": cats}
    sets = data.get("datasets") if isinstance(data.get("datasets"), dict) else {data.get("dataset", "visa"): data}
    meta = dict(label="exploratory", caveat="Fewer good references than the frozen config; settings otherwise frozen.")
    for name, ds in sorted(sets.items()):
        d = ACC2_ALIASES.get(str(name).lower())
        if d is None:
            raise ValueError(f"few-shot: unknown dataset {name!r}; map it in ACC2_ALIASES")
        macro = ds.get("macro") or {}
        cats = ds.get("categories") or {}
        for k in FEWSHOT_KS:
            value = _fewshot_value(macro.get(str(k), macro.get(f"k{k}")))
            per_cat = {c: _fewshot_value(v.get(str(k), v.get(f"k{k}"))) for c, v in cats.items()}
            per_cat = {c: v for c, v in per_cat.items() if v is not None}
            if per_cat:
                mean = sum(per_cat.values()) / len(per_cat)
                if value is not None and abs(value - mean) > ACC2_TOL:
                    raise ValueError(f"few-shot: {name} k={k} macro {value} != mean of categories {mean:.6f}")
                value = mean if value is None else value
            if value is None:
                continue
            n = f"macro over {len(per_cat)} categories" if per_cat else "macro"
            add(f"fewshot.{d}.k{k}", value, auc(value), rel, n=n, k=k, **meta)
            for c, v in sorted(per_cat.items()):
                if re.fullmatch(r"[a-z0-9_]+", c):
                    add(f"fewshot.{d}.cat.{c}.k{k}", v, auc(v), rel, k=k, **meta)


# ---- T-B11: per-image scores (threshold explorer) and per-defect-type recall ----
BREAKDOWN_DIR = "experiments/2026-12-27-breakdown"
EXPLORER = ROOT / "app/visurex_app/reviewer/explorer.json"
BD_COLUMNS = {
    "score": ("image_score", "score", "anomaly_score", "s"),
    "label": ("label", "is_defect", "is_defective", "defective", "y_true", "gt", "target", "anomaly"),
    "type": ("defect_type", "type", "defect", "category", "folder"),
    "threshold": ("threshold", "tau", "calibrated_threshold", "thr"),
    "dataset": ("dataset", "part", "data"),
    "model": ("model", "method", "recipe", "condition", "config"),
    "seed": ("seed",),
    "file": ("file", "path", "image", "filename", "name"),
    "recall": ("recall", "defect_recall"),
    "caught": ("caught", "tp", "n_caught", "flagged"),
    "n": ("n", "n_defect", "n_defective", "count", "total"),
}
TRUE = {"1", "true", "yes", "defect", "defective", "bad", "ng", "anomaly", "anomalous"}
FALSE = {"0", "false", "no", "good", "ok", "normal"}


def bd_columns(header):
    return {k: next((c for c in names if c in header), None) for k, names in BD_COLUMNS.items()}


def bd_dataset(path, row, columns):
    text = (row[columns["dataset"]] if columns["dataset"] else path.stem).lower()
    if "ksdd" in text or "kolektor" in text:
        return "ksdd2"
    if "screw" in text:
        return "screw"
    return None


def bd_model(text):
    """exp: the exploratory 448 px, k=16 model behind Try it; base: the published 224 px, k=8 baseline."""
    t = str(text).lower()
    if any(w in t for w in ("baseline", "published", "l0", "224")):
        return "base"
    if any(w in t for w in ("explor", "448")):
        return "exp"
    return None


def bd_label(row, columns):
    if columns["label"]:
        raw = str(row[columns["label"]]).strip().lower()
        if raw in TRUE:
            return 1
        if raw in FALSE:
            return 0
        raise ValueError(f"Unreadable label {raw!r}")
    return int(str(row[columns["type"]]).strip().lower() not in ("good", "ok", "normal"))


def pick_group(groups, dataset):
    """One score set per dataset: the Try-it model (448 px, k=16, seed 0) for screw, the full pool seed 1 for KSDD2."""
    def rank(key):
        model, seed = (str(x).lower() for x in key)
        if dataset == "screw":
            return (bd_model(model) != "exp", "16" not in model, seed not in ("0", ""), key)
        return (not model.startswith(("full", "all")) and model != "", seed not in ("1", ""), key)
    return sorted(groups, key=rank)[0]


def breakdown(add, folder=None):
    """Read the breakdown CSVs when present. Returns explorer data (or None) and adds results keys."""
    folder = ROOT / (folder or BREAKDOWN_DIR)
    explorer = {}
    per_type = {}
    for path in sorted(folder.glob("*.csv")) if folder.is_dir() else []:
        with path.open(encoding="utf-8") as handle:
            table = list(csv.DictReader(handle))
        if not table:
            continue
        columns = bd_columns(set(table[0]))
        rel = path.relative_to(ROOT).as_posix()
        if columns["score"] and (columns["label"] or columns["type"]):
            if not columns["threshold"]:
                raise ValueError(f"{path.name}: add a threshold column or map it in BD_COLUMNS")
            groups = {}
            for row in table:
                dataset = bd_dataset(path, row, columns)
                if dataset is None:
                    raise ValueError(f"{path.name}: cannot tell screw from KolektorSDD2; add a dataset column")
                key = (row[columns["model"]] if columns["model"] else "", row[columns["seed"]] if columns["seed"] else "")
                groups.setdefault(dataset, {}).setdefault(key, []).append(row)
            for dataset, by_group in groups.items():
                if dataset in explorer:
                    continue
                key = pick_group(by_group, dataset)
                rows = by_group[key]
                thresholds = {round(float(r[columns["threshold"]]), 9) for r in rows}
                assert len(thresholds) == 1, f"{path.name}: one calibrated threshold per score set, got {len(thresholds)}"
                tau = float(rows[0][columns["threshold"]])
                points = sorted((round(float(r[columns["score"]]), 6), bd_label(r, columns)) for r in rows)
                explorer[dataset] = dict(source=rel, source_commit=source_commit(rel), model=plain_label(key[0]), seed=plain_label(key[1]),
                                         threshold=tau, scores=[list(p) for p in points])
                label = "exploratory" if dataset == "screw" else "published"
                P = f"explore.{dataset}."
                n_good = sum(1 for _, y in points if y == 0)
                n_def = len(points) - n_good
                caught = sum(1 for s, y in points if y == 1 and s > tau)
                fa = sum(1 for s, y in points if y == 0 and s > tau)
                add(P + "threshold", tau, f"{tau:.4f}", rel, label=label)
                for name, value in (("n_good", n_good), ("n_defect", n_def), ("caught", caught), ("false_alarms", fa)):
                    add(P + name, value, str(value), rel, label=label)
                add(P + "recall", caught / n_def, f"{caught / n_def * 100:.1f}%", rel, label=label, n=f"{n_def} defective")
                add(P + "fa_rate", fa / n_good, f"{fa / n_good * 100:.1f}%", rel, label=label, n=f"{n_good} good")
                lo, hi = points[0][0], points[-1][0]
                add(P + "min", lo, f"{lo:.4f}", rel, label=label)
                add(P + "max", hi, f"{hi:.4f}", rel, label=label)
                desc = " · ".join(x for x in (plain_label(key[0]), f"seed {plain_label(key[1])}" if plain_label(key[1]) else "") if x)
                if desc:
                    add(P + "model", desc, desc, rel, label=label)
        elif columns["type"] and (columns["recall"] or (columns["caught"] and columns["n"])):
            for row in table:
                if columns["dataset"] and bd_dataset(path, row, columns) != "screw":
                    continue
                model = bd_model(row[columns["model"]]) if columns["model"] else "exp"
                kind = str(row[columns["type"]]).strip().lower().replace(" ", "_")
                if model is None or kind in ("good", "all", "total", "overall"):
                    continue
                caught = int(float(row[columns["caught"]])) if columns["caught"] else None
                n = int(float(row[columns["n"]])) if columns["n"] else None
                recall = float(row[columns["recall"]]) if columns["recall"] else caught / n
                per_type.setdefault((model, kind), []).append(dict(recall=recall, caught=caught, n=n, src=rel))
    for (model, kind), seeds in sorted(per_type.items()):
        rel = seeds[0]["src"]
        P = f"breakdown.{model}.{kind}."
        mean = math.fsum(s["recall"] for s in seeds) / len(seeds)  # exact sum: same bytes on every OS and file order
        label = "exploratory" if model == "exp" else "published"
        add(P + "recall", mean, f"{mean * 100:.0f}%", rel, label=label, n=f"{len(seeds)} seeds" if len(seeds) > 1 else "")
        add(P + "seeds", len(seeds), str(len(seeds)), rel, label=label)
        if len(seeds) > 1:
            lo, hi = min(s["recall"] for s in seeds), max(s["recall"] for s in seeds)
            add(P + "recall_lo", lo, f"{lo * 100:.0f}%", rel, label=label)
            add(P + "recall_hi", hi, f"{hi * 100:.0f}%", rel, label=label)
        if seeds[0]["n"] is not None:
            add(P + "n", seeds[0]["n"], str(seeds[0]["n"]), rel, label=label)
        if all(s["caught"] is not None for s in seeds) and len(seeds) == 1:
            add(P + "caught", seeds[0]["caught"], str(seeds[0]["caught"]), rel, label=label)
    return explorer or None


# ---- T-B11 F: scoring latency on the dev laptop (T-INDUSTRY-2) ----
LATENCY_CSV = "experiments/2026-12-27-latency/latency.csv"
LAT_COLUMNS = {
    "device": ("device", "target", "kind", "processor"),
    "runtime": ("runtime", "provider", "execution_provider", "ep", "backend", "engine", "framework"),
    "hardware": ("hardware", "hardware_string", "device_name", "gpu_name", "cpu_name", "name"),
    "p50": ("p50_ms", "p50", "median_ms", "latency_p50_ms"),
    "p95": ("p95_ms", "p95", "latency_p95_ms"),
    "runs": ("runs", "n_runs", "timed_runs", "n", "iterations"),
    "warmup": ("warmup", "n_warmup", "warmup_runs"),
}


def plain_label(text):
    """A short text label from a data file (runtime, hardware, model name), or "" when it looks like a path,
    an address or a command line: those can carry a person's name (C:\\Users\\<name>, /home/<name>) and are
    never shown. Only numbers and these short labels are read from the latency and breakdown files."""
    t = str(text or "").strip()
    if not t or len(t) > 80 or re.search(r"[\\/@]|^[A-Za-z]:|\.(py|exe|json|csv)\b|--", t):
        return ""
    return t


def slug(text):
    return "".join(c if c.isalnum() else "_" for c in str(text).lower()).strip("_") or "x"


def latency(add, path=None):
    rel = path or LATENCY_CSV
    file = ROOT / rel
    if not file.is_file():
        return
    with file.open(encoding="utf-8") as handle:
        table = list(csv.DictReader(handle))
    if not table:
        return
    columns = {k: next((c for c in names if c in table[0]), None) for k, names in LAT_COLUMNS.items()}
    missing = [k for k in ("p50", "p95") if not columns[k]]
    if missing or not (columns["device"] or columns["runtime"] or columns["hardware"]):
        raise ValueError(f"{rel}: add columns {missing or ['device']} or map them in LAT_COLUMNS")
    seen = set()
    for row in table:
        text = " ".join(str(row[columns[k]]) for k in ("device", "runtime", "hardware") if columns[k]).lower()
        kind = "gpu" if any(w in text for w in ("gpu", "cuda", "nvidia", "gtx", "rtx", "tensorrt")) else "cpu"
        runtime = plain_label(row[columns["runtime"]]) if columns["runtime"] else ""
        key = kind + ("_" + slug(runtime) if runtime else "")
        while key in seen:
            key += "_2"
        seen.add(key)
        P = f"latency.{key}."
        add(P + "kind", kind.upper(), kind.upper(), rel, label="exploratory")
        for field in ("p50", "p95"):
            value = float(row[columns[field]])
            add(P + field + "_ms", value, f"{value:.1f}", rel, label="exploratory",
                caveat="dev laptop, scoring only, not end-to-end capture")
        if runtime:
            add(P + "runtime", runtime, runtime, rel, label="exploratory")
        hw = plain_label(row[columns["hardware"]]) if columns["hardware"] else ""
        if hw:
            add(P + "hardware", hw, hw, rel, label="exploratory")
        for field in ("runs", "warmup"):
            if columns[field] and str(row[columns[field]]).strip():
                value = int(float(row[columns[field]]))
                add(P + field, value, str(value), rel, label="exploratory")


# ---- T-B11 E: in-browser live run (T-INDUSTRY-1 model pack) ----
LIVE_DIR = "app/visurex_app/static/demo/mvtec_screw/model"
# onnxruntime-web 1.21.0 (pinned in app/package.json), self-hosted under /static/ort/:
# ort.webgpu.min.mjs + ort-wasm-simd-threaded.jsep.mjs + ort-wasm-simd-threaded.jsep.wasm.
RUNTIME_BYTES = 347693 + 53602 + 23914392
PARITY_LIMIT = 0.001
DIFF_KEYS = ("abs_diff", "absdiff", "diff", "|diff|", "delta", "abs_error", "error")
RECORDED_KEYS = ("recorded", "recorded_score", "expected", "reference", "python", "python_score", "torch",
                 "pytorch", "torch_score", "image_score")
ONNX_KEYS = ("onnx", "onnx_score", "onnxruntime", "onnxruntime_score", "ort", "ort_score", "score_onnx")


def parity_diffs(data):
    """|diff| per image from parity.json, whatever its exact layout (list, {rows: [...]}, or {sample: row})."""
    if isinstance(data, dict):
        inner = next((data[k] for k in ("rows", "samples", "images", "results", "parity", "per_image")
                      if isinstance(data.get(k), (list, dict))), None)
        data = inner if inner is not None else {k: v for k, v in data.items() if isinstance(v, dict)}
        if isinstance(data, dict):
            data = list(data.values())
    diffs = []
    for row in data:
        diff = next((row[k] for k in DIFF_KEYS if k in row), None)
        if diff is None:
            rec = next((row[k] for k in RECORDED_KEYS if k in row), None)
            got = next((row[k] for k in ONNX_KEYS if k in row), None)
            if rec is None or got is None:
                raise ValueError(f"parity.json row without a diff or a recorded/onnx pair: {sorted(row)}")
            diff = float(got) - float(rec)
        diffs.append(abs(float(diff)))
    return diffs


def file_entry(meta, name, default):
    """(file name, [part names]) for the encoder or the bank, as bank.json lists it."""
    entry = meta.get(name) or (meta.get("files") or {}).get(name) or default
    if isinstance(entry, str):
        return entry, []
    file = entry.get("file") or entry.get("name") or entry.get("path") or default
    parts = entry.get("parts") or entry.get("chunks") or []
    return file, [p if isinstance(p, str) else (p.get("file") or p.get("name") or p.get("path")) for p in parts]


def live(add, folder=None):
    rel_dir = folder or LIVE_DIR
    root = ROOT / rel_dir
    bank_json, parity_json = root / "bank.json", root / "parity.json"
    if not (bank_json.is_file() and parity_json.is_file()):
        return
    meta = json.loads(bank_json.read_text(encoding="utf-8"))
    prel = parity_json.relative_to(ROOT).as_posix()
    brel = bank_json.relative_to(ROOT).as_posix()
    diffs = parity_diffs(json.loads(parity_json.read_text(encoding="utf-8")))
    worst = max(diffs) if diffs else float("inf")
    ok = len(diffs) >= 6 and worst <= PARITY_LIMIT
    add("live.parity_ok", "true" if ok else "false", "Yes" if ok else "No", prel, label="exploratory")
    add("live.parity_n", len(diffs), str(len(diffs)), prel, label="exploratory")
    if diffs:
        add("live.parity_max_diff", worst, f"{worst:.6f}", prel, label="exploratory")
    add("live.parity_limit", PARITY_LIMIT, f"{PARITY_LIMIT:.3f}", "rule:T-INDUSTRY-1 parity bar |diff| <= 0.001",
        label="rule", commit=source_commit(prel))
    # Staging serves UTF-8/LF metadata on every platform; CRLF must not change
    # a model's displayed payload size or the deterministic fact table.
    total = len(bank_json.read_bytes().replace(b"\r\n", b"\n"))
    for name, default in (("encoder", "encoder.onnx"), ("bank", "bank.bin")):
        file, parts = file_entry(meta, name, default)
        if not parts and not (root / file).is_file():
            parts = sorted((p.name for p in root.glob(file + ".part*")), key=lambda n: int(n.rsplit("part", 1)[1]))
        paths = [root / p for p in parts] if parts else [root / file]
        missing = [p.name for p in paths if not p.is_file()]
        if missing:
            raise ValueError(f"{brel}: listed files are missing: {missing}")
        total += sum(p.stat().st_size for p in paths)
    add("live.model_bytes", total, str(total), brel, label="exploratory")
    # T-B16: the browser run itself, in headless Chromium (scripts/live_parity.mjs), on the served images.
    # The button shows only when every recorded image matches its recorded score within the bar there too.
    browser = root / "browser_parity.json"
    if browser.is_file():
        bp = json.loads(browser.read_text(encoding="utf-8"))
        brel_p = browser.relative_to(ROOT).as_posix()
        bdiffs = [abs(float(r["live"]) - float(r["recorded"])) for r in bp.get("rows", []) if r.get("recorded") is not None]
        bworst = max(bdiffs) if bdiffs else float("inf")
        bok = ok and len(bdiffs) >= 6 and bworst <= PARITY_LIMIT
        add("live.browser_parity_ok", "true" if bok else "false", "Yes" if bok else "No", brel_p, label="exploratory")
        add("live.browser_n", len(bdiffs), str(len(bdiffs)), brel_p, label="exploratory")
        if bdiffs:
            add("live.browser_max_diff", bworst, f"{bworst:.4f}", brel_p, label="exploratory")
        if bp.get("ep"):
            add("live.browser_ep", bp["ep"], {"wasm": "WASM", "webgpu": "WebGPU"}.get(bp["ep"], bp["ep"]), brel_p, label="exploratory")
    add("live.runtime_bytes", RUNTIME_BYTES, str(RUNTIME_BYTES),
        "rule:onnxruntime-web 1.21.0 dist sizes (ort.webgpu.min.mjs + jsep .mjs/.wasm), pinned in app/package.json",
        label="rule", commit=source_commit(brel))
    mb = (total + RUNTIME_BYTES) / 1e6
    add("live.download_mb", mb, f"{mb:.0f}", brel, label="computed", inputs={"model_bytes": total, "runtime_bytes": RUNTIME_BYTES})


def model_card(add):
    """T-B16 /model: the Try-it model as bank.json describes it (the exported encoder, bank and rule)."""
    rel = LIVE_DIR + "/bank.json"
    path = ROOT / rel
    if not path.is_file():
        return
    meta = json.loads(path.read_text(encoding="utf-8"))
    pre = meta.get("preprocess", {})
    agg = meta.get("aggregation", {})
    rows = [
        ("card.backbone", meta.get("model"), meta.get("model")),
        ("card.input_px", int(meta["input_shape"][-1]), str(meta["input_shape"][-1])),
        ("card.resize_px", int(pre["resize"]), str(pre["resize"])),
        ("card.k", int(meta["k"]), str(meta["k"])),
        ("card.bank_patches", int(meta["shape"][0]), str(meta["shape"][0])),
        ("card.dim", int(meta["shape"][1]), str(meta["shape"][1])),
        ("card.patch_grid", int(meta["patch_grid"][0]), str(meta["patch_grid"][0])),
        ("card.metric", meta["metric"], meta["metric"]),
        ("card.top_patches", int(meta["top_patches"]), str(meta["top_patches"])),
        ("card.top_frac", float(agg.get("frac", 0)), f"{float(agg.get('frac', 0)) * 100:.0f}%"),
        ("card.threshold", float(meta["threshold"]), f"{float(meta['threshold']):.4f}"),
        ("card.calibration_n", int(meta["calibration_n"]), str(meta["calibration_n"])),
        ("card.calibration_rank", int(meta["calibration_rank"]), str(meta["calibration_rank"])),
        ("card.seed", int(meta["seed"]), str(meta["seed"])),
        ("card.opset", int(meta["opset"]), str(meta["opset"])),
        ("card.precision", meta["precision"], meta["precision"]),
        ("card.encoder_sha8", meta["encoder"]["sha256"][:8], meta["encoder"]["sha256"][:8]),
        ("card.bank_sha8", meta["bank"]["sha256"][:8], meta["bank"]["sha256"][:8]),
        ("card.export_commit", meta["execution_commit"], meta["execution_commit"][:7]),
        ("card.created", meta["created_at"][:10], meta["created_at"][:10]),
    ]
    for key, value, display in rows:
        add(key, value, display, rel, label="exploratory")


def tools(add, values, code_sha):
    """T-B16 tools on /evidence and /sampling: the VisureX bounds they start from, and their example inputs."""
    # Screw exploratory (the Try-it model): one-sided 95% Clopper-Pearson bounds on its breakdown counts.
    if "explore.screw.caught" in values:
        src = values["explore.screw.caught"]["source"]
        caught, n_def = values["explore.screw.caught"]["value"], values["explore.screw.n_defect"]["value"]
        fa, n_good = values["explore.screw.false_alarms"]["value"], values["explore.screw.n_good"]["value"]
        lb, ub = lower_bound(caught, n_def), upper_bound(fa, n_good)
        add("explore.screw.recall_lb95", lb, f"{lb * 100:.1f}%", src, label="exploratory",
            n=f"{caught} of {n_def} caught", inputs={"x": caught, "n": n_def, "confidence": .95})
        add("explore.screw.fa_ub95", ub, f"{ub * 100:.1f}%", src, label="exploratory",
            n=f"{fa} of {n_good} good flagged", inputs={"x": fa, "n": n_good, "confidence": .95})
    add("tools.table_source", "MIL-STD-105E", "MIL-STD-105E", "app/visurex_app/reviewer/sampling.py", label="rule")
    rule = "rule:T-B16 example input for the tools (not a plant figure)"
    add("tools.example_p", 0.01, "1%", rule, label="rule", commit=code_sha)
    add("tools.example_lot", 5000, "5000", rule, label="rule", commit=code_sha)
    add("tools.example_aql", 1.0, "1.0", rule, label="rule", commit=code_sha)


TESTSETS = (("screw", "app/visurex_app/static/demo/mvtec_screw/testset/testset.json"),
            ("ksdd2", "app/visurex_app/static/demo/ksdd2/testset/testset.json"))


def testset(add, part, rel):
    """Try it "Pick any test image" (T-B14): counts and threshold of an exported test set, when present.
    Uses the page's own reader (visurex_app/reviewer/testset.py) so page and numbers agree."""
    path = ROOT / rel
    if not path.is_file():
        return
    import sys
    sys.path.insert(0, str(ROOT / "app"))
    from visurex_app.reviewer.testset import parse
    items, threshold = parse(json.loads(path.read_text(encoding="utf-8")), part, path.parent)
    P = f"testset.{part}."
    good = sum(i["good"] for i in items)
    defects = len(items) - good
    caught = sum(i["flagged"] and not i["good"] for i in items)
    false_alarms = sum(i["flagged"] and i["good"] for i in items)
    add(P + "n", len(items), str(len(items)), rel, label="exploratory", n=f"{good} good, {defects} defective")
    add(P + "good", good, str(good), rel, label="exploratory")
    add(P + "defects", defects, str(defects), rel, label="exploratory")
    add(P + "caught", caught, str(caught), rel, label="exploratory")
    add(P + "false_alarms", false_alarms, str(false_alarms), rel, label="exploratory")
    add(P + "threshold", threshold, f"{threshold:.4f}", rel, label="exploratory")


# ---- What more compute unlocks: run facts, development values and published results of the same method family ----
COMPUTE_JSON = "experiments/2026-12-28-compute/COMPUTE_ROADMAP.json"
COMPUTE_KINDS = ("fact", "dev", "pub", "proj", "ask", "plan")


def compute_roadmap(add, code_sha=None, path=None):
    """compute.* rows from COMPUTE_ROADMAP.json; projections must name an http(s) source."""
    rel = path or COMPUTE_JSON
    file = ROOT / rel
    if not file.is_file():
        return
    data = json.loads(file.read_text(encoding="utf-8"))
    exp_commit = data["exp_commit"]
    for key, row in data["entries"].items():
        if row["kind"] not in COMPUTE_KINDS:
            raise ValueError(f"{rel}: {key} has unknown kind {row['kind']!r}")
        evidence = row["evidence"]
        if row["kind"] in ("proj", "pub") and not evidence.startswith("https://"):
            raise ValueError(f"{rel}: {key} needs a published source link")
        if evidence.startswith("exp:"):
            evidence = "blob/" + exp_commit + "/" + evidence[4:]
        elif evidence.startswith("commit:"):
            evidence = "commit/" + evidence[7:]
        elif not evidence.startswith("https://") and evidence != "rule":
            evidence = "blob/" + source_commit(evidence) + "/" + evidence
        display = row["display"]
        if (row["kind"] in ("dev", "proj") and "AUROC" in row["note"]
                and isinstance(row["value"], float) and 0 <= row["value"] <= 1):
            display = auc(row["value"])
        add("compute." + key, row["value"], display, rel, label=row["label"], kind=row["kind"],
            evidence=evidence, note=row["note"])
    entries = data["entries"]
    if "plan.claim_caught" in entries and "plan.claim_defects" in entries:
        x, n = entries["plan.claim_caught"]["value"], entries["plan.claim_defects"]["value"]
        lb = cp_lower(x, n)
        add("compute.plan.claim_lb95", lb, f"{lb * 100:.1f}%",
            f"computed:Clopper-Pearson one-sided 95% lower bound, {x} of {n} caught", label="computed",
            commit=code_sha, kind="plan", evidence="rule", note="Lower bound if the claim rule is met",
            inputs={"x": x, "n": n, "confidence": .95})
    if "fact.own_bad" in entries:
        n = entries["fact.own_bad"]["value"]
        lb = cp_lower(n, n)
        add("compute.plan.lb_all_of_small", lb, f"{lb * 100:.1f}%",
            f"computed:Clopper-Pearson one-sided 95% lower bound, {n} of {n} caught", label="computed",
            commit=code_sha, kind="plan", evidence="rule", note="Best possible lower bound with this few defects",
            inputs={"x": n, "n": n, "confidence": .95})


def generate():
    values = {}

    def add(key, value, display, source, label="published", n="", commit=None, **extra):
        values[key] = dict(value=value, display=display, source=source,
                           source_commit=commit or source_commit(source),
                           n=n, label=label, **extra)

    s2 = "docs/sprint/S2_RESULTS/summary.json"
    summary = json.loads((ROOT / s2).read_text())
    macro = next(r for r in summary["macro"] if
                 (r["group"], r["method"], r["k"]) == ("all", "dinov2_vits14", "8"))
    add("mvtec.macro_auroc_k8", macro["mean"], auc(macro["mean"]), s2,
        n=f'{len(macro["categories"])} categories, 3 seeds', ci95=macro["ci95"])
    for method, key in (("dinov2_vits14", "screw.auroc_k8"),
                        ("patchcore_wrn50", "screw.patchcore_auroc_k8")):
        row = next(r for r in summary["category_results"] if
                   (r["category"], r["method"], r["k"]) == ("screw", method, "8"))
        value = row["image_auroc"]["mean"]
        add(key, value, auc(value), s2, n="3 seeds")

    probe = "experiments/2026-12-27-probe/per_seed.csv"
    with (ROOT / probe).open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    selected = [r for r in rows if r["method"] == "ViT-S-14-448" and r["k"] == "16"]
    assert sorted(int(r["seed"]) for r in selected) == [0, 1, 2]
    value = sum(float(r["auroc"]) for r in selected) / len(selected)
    add("probe.screw_auroc_vits448_k16", value, auc(value), probe,
        label="exploratory", n="3 seeds",
        caveat="Settings (448 px, k=16) chosen after the published run; threshold still set on train-good images.")
    for field, count, key in (("n_good", 41, "screw.test_good"),
                              ("n_defect", 119, "screw.test_defective")):
        assert {int(r[field]) for r in rows} == {count}
        add(key, count, str(count), probe, label="exploratory", n="test images")

    prereg = "experiments/2026-12-27-probe/PREREG.md"
    sha = git("rev-parse", "bf4c170")
    add("prereg.commit", sha, sha[:7], prereg, label="rule", commit=sha)
    date = git("show", "-s", "--format=%cI", sha).replace("+00:00", "Z")
    shown = date[:10] + " " + date[11:16] + " UTC"
    add("prereg.committed_utc", date, shown, prereg, label="rule", commit=sha)
    refs = git("for-each-ref", "--format=%(refname:short)",
               "refs/remotes/origin/exp", "refs/remotes/origin/prereg").splitlines()
    found = []
    for ref in refs:
        for path in git("ls-tree", "-r", "--name-only", ref).splitlines():
            name = Path(path).name.lower()
            if ("confirm" in name or "prereg_result" in name) and name.endswith((".md", ".csv", ".json")):
                found.append(dict(branch=ref, path=path))
    result_path = "experiments/2026-12-27-push/confirmatory.csv"
    if found and (ROOT / result_path).is_file():
        with (ROOT / result_path).open(encoding="utf-8") as handle:
            primary = [r for r in csv.DictReader(handle)
                       if r["size"] == "448" and r["k"] == "8"]
        assert sorted(int(r["seed"]) for r in primary) == [0, 1, 2]
        passed = sum(r["passed"] == "True" for r in primary) >= 2
        status = "pass" if passed else "miss"
        add("prereg.status", status, status.capitalize(), result_path, label="published")
        median = sorted(primary, key=lambda r: float(r["recall"]))[1]
        for key, field in (("prereg.caught", "caught"), ("prereg.false_alarms", "false_alarms"),
                           ("prereg.recall_lb95", "recall_lb95"), ("prereg.fa_ub95", "fa_ub95")):
            value = float(median[field]) if "95" in key else int(median[field])
            display = f"{value*100:.1f}%" if "95" in key else str(value)
            add(key, value, display, result_path, label="published")
        add("prereg.seeds", len(primary), str(len(primary)), result_path, label="published")
        # T-B18: every seed beside the median (seed order as in the file), read from the same rows.
        for r in sorted(primary, key=lambda r: int(r["seed"])):
            s = int(r["seed"])
            add(f"prereg.seed.{s}.caught", int(r["caught"]), r["caught"], result_path, label="published")
            add(f"prereg.seed.{s}.false_alarms", int(r["false_alarms"]), r["false_alarms"], result_path,
                label="published")
        add("prereg.median_seed", int(median["seed"]), median["seed"], result_path, label="published")
        # The model behind the pre-registered run, read from the confirmatory rows themselves.
        assert len({(r["size"], r["rotation"], r["k"], r["execution_commit"]) for r in primary}) == 1
        add("prereg.model_px", int(median["size"]), median["size"], result_path, label="published")
        add("prereg.model_k", int(median["k"]), median["k"], result_path, label="published")
        rotation = median["rotation"] == "True"
        add("prereg.model_rotation", "true" if rotation else "false", "rotation" if rotation else "no rotation",
            result_path, label="published")
        run = median["execution_commit"]
        add("prereg.run_commit", run, run[:7], result_path, label="published")
        seeds_passed = sum(r["passed"] == "True" for r in primary)
        add("prereg.seeds_passed", seeds_passed, str(seeds_passed), result_path, label="published")
        for key, field, count in (("prereg.recall", "recall", 119),
                                  ("prereg.false_alarm_rate", "false_alarm_rate", 41)):
            value = float(median[field])
            add(key, value, f"{value*100:.1f}%", result_path, n=f"{count} test images",
                bounds=dict(recall_lb95=float(median["recall_lb95"]),
                            fa_ub95=float(median["fa_ub95"])))
    elif found:
        raise ValueError(f"Copy the discovered confirmatory evidence first: {found}")
    else:
        add("prereg.status", "pending", "Pending", prereg, label="rule", commit=sha)

    # The pass bar fixed in PREREG.md section 5 before the run (never lowered after it).
    add("prereg.bar_caught", 108, "108", prereg, label="rule", commit=sha)
    add("prereg.bar_recall", 0.90, "90%", prereg, label="rule", commit=sha)
    add("prereg.bar_recall_lb", 0.80, "80%", prereg, label="rule", commit=sha)
    add("prereg.bar_fa", 2, "2", prereg, label="rule", commit=sha)

    manifest_path = "docs/platform/release_manifest.json"
    manifest = json.loads((ROOT / manifest_path).read_text())
    encoder = next(f for f in manifest["files"] if f["path"] == "dinov2-vits14.onnx")
    add("model.encoder_bytes", encoder["bytes"], str(encoder["bytes"]), manifest_path)
    add("model.encoder_sha8", encoder["sha256"][:8], encoder["sha256"][:8], manifest_path)
    megabytes = encoder["bytes"] / 1e6
    add("model.encoder_mb", megabytes, f"{megabytes:.0f}", manifest_path)
    add("model.encoder_mb1", megabytes, f"{megabytes:.1f}", manifest_path)

    script = "app/scripts/build_results_json.py"
    # Code provenance is the last commit that actually touched this generator.
    code_sha = source_commit(script) or git("rev-parse", "HEAD")
    for x in (0, 1, 2):
        upper = upper_bound(x, 41)
        if x == 0:
            assert abs(upper - .0705) < .0005
        add(f"fa.{x}_of_41_upper95", upper, f"{upper*100:.1f}%",
            "computed:clopper_pearson_upper_one_sided_95", label="computed",
            n="41 good images", commit=code_sha, inputs={"x": x, "n": 41, "confidence": .95})
        observed = x / 41
        add(f"fa.{x}_of_41_observed", observed, f"{observed*100:.1f}%",
            "computed:observed_rate", label="computed", n="41 good images",
            commit=code_sha, inputs={"x": x, "n": 41})
    for key, value in (("evidence.assist_defective", 29), ("evidence.assist_good", 59)):
        add(key, value, str(value), "rule:REVAMP_PLAN v7.2 §8b (1F-16, 1F-17)",
            label="rule", commit=code_sha)
    # What the Assisting bar proves: one-sided 95% Clopper-Pearson bounds at x = n caught and 0 of n flagged.
    # Shown rounded the safe way: the lower bound down, the upper bound up.
    lb = lower_bound(29, 29)
    assert abs(lb - .05 ** (1 / 29)) < 1e-9
    add("evidence.assist_recall_lb95", lb, f"{math.floor(lb * 100):.0f}%",
        "rule:Clopper-Pearson one-sided 95% lower bound, x of n caught (shown rounded down)", label="computed",
        n="29 defective", commit=code_sha, inputs={"x": 29, "n": 29, "confidence": .95}, exact=round(lb, 6))
    ub = upper_bound(0, 59)
    assert abs(ub - (1 - .05 ** (1 / 59))) < 1e-9
    add("evidence.assist_fa_ub95", ub, f"{math.ceil(ub * 100):.0f}%",
        "rule:Clopper-Pearson one-sided 95% upper bound, x of n good flagged (shown rounded up)", label="computed",
        n="59 good", commit=code_sha, inputs={"x": 0, "n": 59, "confidence": .95}, exact=round(ub, 6))

    # Try it step 1: the simulated part setup (nothing is saved; owner-approved T-B10 copy).
    add("try.setup.views", 4, "4", "rule:T-B10 simulated part setup (owner-approved)", label="rule", commit=code_sha)
    # The checks are the five MVTec AD screw defect types (SCREW_CHECKS in app/visurex_app/routes/reviewer.py, T-B13).
    add("try.setup.checks", 5, "5", "rule:T-B13 screw checks = the MVTec AD screw defect types (SCREW_CHECKS)",
        label="rule", commit=code_sha)

    demo_part(add, "app/visurex_app/static/demo/mvtec_screw", "", "thread_top_000")
    demo_part(add, "app/visurex_app/static/demo/mvtec_bottle", "bottle.", None)
    # KolektorSDD2 Try-it tab (T-B11 D): only when T-INDUSTRY-3 has exported static/demo/ksdd2/.
    demo_part(add, KSDD2_DEMO, "kdemo.", None)
    mvtec_categories(add, summary, s2)
    ksdd2(add, code_sha)
    kconfirm(add, code_sha)
    visa(add)
    accuracy_v2(add, code_sha)
    tested(add, values, code_sha)
    extra_ab(add, values)
    extra_cpu(add)
    extra_fewshot(add, values)
    compute_roadmap(add, code_sha)
    generate.explorer = breakdown(add)
    latency(add)
    live(add)
    model_card(add)
    tools(add, values, code_sha)
    for part, rel in TESTSETS:
        testset(add, part, rel)

    # Presentation constants from the approved task and fixed protocol.
    constants = {"1.0": 1., "0.5": .5, "0.75": .75, "0.50": .5, "0.60": .6, "0.70": .7, "0.80": .8, "0.90": .9, "1.00": 1., "0.6": .6, "0.7": .7, "0.8": .8, "0.9": .9, "5%": .05, "95%": .95, "100%": 1., "100.0%": 1.,
                 "50%": .5, "60%": .6, "70%": .7, "75%": .75, "80%": .8, "90%": .9,
                 "0": 0, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5,
                 "8": 8, "14": 14, "16": 16, "64": 64, "224": 224, "448": 448,
                 "26": 26, "2026": 2026, "1024": 1024, "0.13": .13, "0.27": .27, "000": "000", "001": "001"}
    for display, value in constants.items():
        add("text." + display.replace(".", "_").replace("%", "pct"),
            value, display, "rule:T-B3 approved mockup presentation and fixed method",
            label="rule", commit=code_sha)
    add("probe.commit_short", source_commit(probe), source_commit(probe)[:7], probe)
    group_counts(values)
    return values


# Count keys (images, defects, caught, references, ...) read better with thousands separators: 4,057 not 4057.
# Pixel sizes, byte sizes, years and other non-count values keep their plain display.
COUNT_LEAVES = {"caught", "missed", "false_alarms", "n_defect", "n_good", "defects", "good", "images",
                "distinct_images", "image_scores", "references", "bank_patches", "claim_caught", "claim_defects"}


def group_counts(values):
    for key, row in values.items():
        v = row["value"]
        if (key.rsplit(".", 1)[-1] in COUNT_LEAVES and isinstance(v, int) and not isinstance(v, bool)
                and abs(v) >= 1000 and row["display"] == str(v)):
            row["display"] = f"{v:,}"


if __name__ == "__main__":
    values = generate()
    if generate.explorer:
        EXPLORER.write_bytes((json.dumps(generate.explorer, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8"))
    elif EXPLORER.is_file():
        EXPLORER.unlink()
    DEST.write_bytes((json.dumps(values, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    for key, row in sorted(values.items()):
        print(f'{key} | {row["display"]} | {row["source"]}')
