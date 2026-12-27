"""Generate reviewer numbers from versioned experiment records."""
import csv
import json
import math
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "app/visurex_app/reviewer/results.json"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def source_commit(path):
    return git("log", "-1", "--format=%H", "--", path)


def upper_bound(x, n):
    lo, hi = 0.0, 1.0
    for _ in range(100):
        p = (lo + hi) / 2
        cdf = sum(math.comb(n, j) * p**j * (1-p)**(n-j) for j in range(x+1))
        if cdf > .05:
            lo = p
        else:
            hi = p
    return (lo + hi) / 2


def demo_part(add, folder, prefix, stamp_id):
    """Keys for one Try-it demo pack. The screw pack keeps its unprefixed keys."""
    asset_root = ROOT / folder
    P = prefix
    samples = []
    for asset in sorted(asset_root.glob("*.json")):
        if asset.name == "calibration.json":
            continue
        sample = json.loads(asset.read_text())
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
            stamp_id = next((a.stem for a in sorted(asset_root.glob("*.json")) if a.name != "calibration.json"
                             and json.loads(a.read_text())["defect_type"] != "good"),
                            sorted(a.stem for a in asset_root.glob("*.json") if a.name != "calibration.json")[0])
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
        calib = json.loads(calib_path.read_text())
        crel = calib_path.relative_to(ROOT).as_posix()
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
        add(f'mvtec.cat.{row["category"]}.auroc_k8', value, f"{value:.3f}", s2, n="3 seeds",
            name=CATEGORY_NAMES.get(row["category"], row["category"]), group=row["group"],
            std=row["image_auroc"]["std"])


KSDD2_DIR = "experiments/2026-12-27-ksdd2"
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
            add(f"ksdd2.{c}.{field}", value, f"{value:.3f}", source, n=f'{row["n_good"]} good, {row["n_defect"]} defective',
                caveat=label, seeds=row["seeds"])
        for field in ("recall", "recall_lb95", "false_alarm_rate", "fa_ub95"):
            value = float(row[field])
            assert 0 <= value <= 1, (c, field)
            add(f"ksdd2.{c}.{field}", value, f"{value*100:.1f}%", source,
                n=f'{row["n_defect" if "recall" in field else "n_good"]} test images', caveat=label, seeds=row["seeds"])
        for field in ("n_good", "n_defect", "seeds"):
            add(f"ksdd2.{c}.{field}", int(row[field]), str(int(row[field])), source, caveat=label)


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
    add("mvtec.macro_auroc_k8", macro["mean"], f'{macro["mean"]:.3f}', s2,
        n=f'{len(macro["categories"])} categories, 3 seeds', ci95=macro["ci95"])
    for method, key in (("dinov2_vits14", "screw.auroc_k8"),
                        ("patchcore_wrn50", "screw.patchcore_auroc_k8")):
        row = next(r for r in summary["category_results"] if
                   (r["category"], r["method"], r["k"]) == ("screw", method, "8"))
        value = row["image_auroc"]["mean"]
        add(key, value, f"{value:.2f}", s2, n="3 seeds")

    probe = "experiments/2026-12-27-probe/per_seed.csv"
    with (ROOT / probe).open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    selected = [r for r in rows if r["method"] == "ViT-S-14-448" and r["k"] == "16"]
    assert sorted(int(r["seed"]) for r in selected) == [0, 1, 2]
    value = sum(float(r["auroc"]) for r in selected) / len(selected)
    add("probe.screw_auroc_vits448_k16", value, f"{value:.2f}", probe,
        label="exploratory", n="3 seeds",
        caveat="exploratory, post-hoc threshold")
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

    # Try it step 1: the simulated part setup (nothing is saved; owner-approved T-B10 copy).
    add("try.setup.views", 4, "4", "rule:T-B10 simulated part setup (owner-approved)", label="rule", commit=code_sha)
    add("try.setup.checks", 3, "3", "rule:T-B10 simulated part setup (owner-approved)", label="rule", commit=code_sha)

    demo_part(add, "app/visurex_app/static/demo/mvtec_screw", "", "thread_top_000")
    demo_part(add, "app/visurex_app/static/demo/mvtec_bottle", "bottle.", None)
    mvtec_categories(add, summary, s2)
    ksdd2(add, code_sha)

    # Presentation constants from the approved task and fixed protocol.
    constants = {"1.0": 1., "0.5": .5, "0.75": .75, "0.50": .5, "0.60": .6, "0.70": .7, "0.80": .8, "0.90": .9, "1.00": 1., "0.6": .6, "0.7": .7, "0.8": .8, "0.9": .9, "5%": .05, "95%": .95,
                 "0": 0, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5,
                 "8": 8, "14": 14, "16": 16, "64": 64, "224": 224, "448": 448,
                 "26": 26, "2026": 2026, "1024": 1024, "0.13": .13, "0.27": .27, "000": "000", "001": "001"}
    for display, value in constants.items():
        add("text." + display.replace(".", "_").replace("%", "pct"),
            value, display, "rule:T-B3 approved mockup presentation and fixed method",
            label="rule", commit=code_sha)
    add("probe.commit_short", source_commit(probe), source_commit(probe)[:7], probe)
    return values


if __name__ == "__main__":
    values = generate()
    DEST.write_text(json.dumps(values, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for key, row in sorted(values.items()):
        print(f'{key} | {row["display"]} | {row["source"]}')
