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
    date = git("show", "-s", "--format=%cI", sha)
    add("prereg.committed_utc", date, date, prereg, label="rule", commit=sha)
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

    manifest_path = "docs/platform/release_manifest.json"
    manifest = json.loads((ROOT / manifest_path).read_text())
    encoder = next(f for f in manifest["files"] if f["path"] == "dinov2-vits14.onnx")
    add("model.encoder_bytes", encoder["bytes"], str(encoder["bytes"]), manifest_path)
    add("model.encoder_sha8", encoder["sha256"][:8], encoder["sha256"][:8], manifest_path)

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
    return values


if __name__ == "__main__":
    values = generate()
    DEST.write_text(json.dumps(values, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for key, row in sorted(values.items()):
        print(f'{key} | {row["display"]} | {row["source"]}')
