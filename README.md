# VisureX

Visual inspection for small metal parts. On a QC bench, VisureX photographs each part from four sides, compares every view with known-good parts, and shows the inspector where to look. The inspector decides.

## Start here

- **Live reviewer site:** https://visurex-demo.vercel.app (results, a hands-on demo, evidence and every source)
- **Technical details:** [How Model v2 works](https://visurex-demo.vercel.app/model#how)
- **What comes next:** [PREREG_2027.md](PREREG_2027.md), the written plan for the MVTec AD 2 test and the January 2027 partner-part test, fixed before any of those images are scored
- **Report and paper:** MSc dissertation and research paper, Joint Master's Degree in Data Science & Artificial Intelligence, IIT Madras and University of Birmingham (December 2026). Shared with reviewers on request (links in the submission)

## Headline results (Model v2, public benchmarks)

Image AUROC: how reliably a defective image scores above a good one (100% = always). Mean of three runs, 95% bootstrap intervals.

| Dataset | Image AUROC | Label |
|---|---|---|
| VisA, held-out half | **94.0%** (92.7–95.2) | Confirmed: tuned on the other half, frozen, predictions written down before scoring |
| MVTec AD, all 15 categories | **98.3%** (97.7–98.8) | Development |
| KolektorSDD2, real production line | **95.3%** (92.9–97.3) | Development |

- On par at 16 references: published AnomalyDINO: 93.8% at 448 px and 94.8% at 672 px, on the full VisA test; ours on the held-out half; indicative, not paired.
- Two pre-registered tests, both published: KolektorSDD2 passed (188 of 246; earlier locked model, good images reused); MVTec screw missed its bar (56 of 119).
- AUROC is not a catch rate: about 6 in 10 screw defects are caught at the frozen threshold, so the inspector decides.
- One good photo per part already reaches 96.5% AUROC on five MVTec AD parts (exploratory).
- 49 of 73 MVTec AD defect types are caught every time.

**Built with:** one laptop GPU (GTX 1650, 4 GB), no training, 16 good photos per part and no defect examples. About 0.7 s per image end to end on the GPU, and under 0.8 s on the laptop CPU alone.

Not yet measured: real plant parts. That starts in January 2027 with a fixed capture jig, under the plan in [PREREG_2027.md](PREREG_2027.md).

## Reproduce the headline numbers

Rebuilds every Model v2 image AUROC and its 95% interval from the saved per-image scores. CPU only; no datasets or GPU needed (about 5 minutes).

```bash
git clone https://github.com/basavarajnaduvinamani/vizurex-edge-ai && cd vizurex-edge-ai
git checkout exp/2026-12-28-accuracy && cd experiments/2026-12-28-accuracy
python -m venv .venv && .venv/bin/pip install numpy scikit-learn
.venv/bin/python extra_ab.py results/phaseB/59106411e0db69a050ca5804730dd38f33e2cf178edb1a461cf621e2254b0b7e out.json
# visa 0.9396 [0.9265, 0.9518] · mvtec 0.9829 [0.9769, 0.9881] · ksdd2 0.9528 [0.9286, 0.9726]
```

`out.json` should be byte-identical to the committed `results/extra/bootstrap_defect_types.json` (checked with Python 3.13, 28 Dec 2026).

## How it works

DINOv2 ViT-S/14, frozen, at 448 px. A bank of patch features from 16 good images per part (plus rotated copies). Each test patch is compared with its nearest reference patch (cosine distance). The image score is the mean of the top 1% of patch scores, and the threshold is the 96th percentile of scores on good images only. Full settings, protocol and compute: [How Model v2 works](https://visurex-demo.vercel.app/model#how).

## Where things are

| Branch | What it holds |
|---|---|
| [`build/reviewer-v1`](https://github.com/basavarajnaduvinamani/vizurex-edge-ai/tree/build/reviewer-v1) | The reviewer site (`app/`), its tests, and the data behind every number |
| [`exp/2026-12-28-accuracy`](https://github.com/basavarajnaduvinamani/vizurex-edge-ai/tree/exp/2026-12-28-accuracy) | Model v2: frozen config, protocol, predictions, per-image scores and results (`experiments/2026-12-28-accuracy/`) |
| [`prereg/2026-12-28-ksdd2`](https://github.com/basavarajnaduvinamani/vizurex-edge-ai/tree/prereg/2026-12-28-ksdd2) | The pre-registered KolektorSDD2 check |
| `main` | Earlier prototype code (backend, browser demo, notebooks) and documentation |

## Run the reviewer site locally

```bash
git checkout build/reviewer-v1
cd app
pip install -r requirements.txt   # see app/README.md
PYTHONPATH=..:. python -m visurex_app serve --mode demo --port 8000
# open http://localhost:8000
```

Tests (from `app/`): `python -m pytest -q tests`, `npm test`, `npx playwright test`. Tests need a full git clone (the generator reads commit history).

Datasets are not stored in this repository. MVTec AD and KolektorSDD2 are CC BY-NC-SA 4.0 (non-commercial); VisA is CC BY 4.0.

## Earlier history

The previous README, with the Phase 1 PatchCore results and the October–December 2026 prototype notes, is kept at [docs/archive/README_2026-12.md](docs/archive/README_2026-12.md).

## Credits

Built by Basavaraj A Naduvinamani, Joint Master's Degree in Data Science & Artificial Intelligence, IIT Madras and University of Birmingham. Under the guidance of Prof. Raghunathan Rengaswamy (primary guide; Center Head, WCTE, IIT Madras) and Dr. Samuel Montero Hernandez (secondary guide; School of Computer Science, University of Birmingham).

See [LICENSE](LICENSE) and [NOTICE](NOTICE).
