# VisureX

Visual inspection for small metal parts. On a QC bench, VisureX photographs each part from four sides, compares every view with known-good parts, and shows the inspector where to look. The inspector decides.

## Start here

- **Live reviewer site:** https://visurex-demo.vercel.app (results, a hands-on demo, evidence and every source)
- **Technical details:** [How Model v2 works](https://visurex-demo.vercel.app/model#how)
- **What comes next:** [PREREG_2027.md](PREREG_2027.md), the written plan for the MVTec AD 2 test and the January 2027 partner-part test, fixed before any of those images are scored
- **Report and paper:** MSc dissertation and research paper, Joint Master's Degree in Data Science & Artificial Intelligence, IIT Madras and University of Birmingham (December 2026)

## Headline results (Model v2, public benchmarks)

Image AUROC: how reliably a defective image scores above a good one (100% = always). Mean of three runs, 95% bootstrap intervals.

| Dataset | Image AUROC | Label |
|---|---|---|
| VisA, held-out half | **94.0%** (92.7–95.2) | Confirmed: tuned on the other half, frozen, predictions written down before scoring |
| MVTec AD, all 15 categories | **98.3%** (97.7–98.8) | Development |
| KolektorSDD2, real production line | **95.3%** (92.9–97.3) | Development |

- On par with the published AnomalyDINO result at 16 references (93.8%); theirs is on the full VisA test, ours on the held-out half: indicative, not paired.
- Two pre-registered tests, both published: KolektorSDD2 passed (188 of 246; earlier locked model, good images reused); MVTec screw missed its bar (56 of 119).
- AUROC is not a catch rate: about 6 in 10 screw defects are caught at the frozen threshold, so the inspector decides.
- One good photo per part already reaches 96.5% AUROC on five MVTec AD parts (exploratory).
- 49 of 73 MVTec AD defect types are caught every time.

**Built with:** one laptop GPU (GTX 1650, 4 GB), no training, 16 good photos per part and no defect examples. About 0.7 s per image end to end on the GPU, and under 0.8 s on the laptop CPU alone.

Not yet measured: real plant parts. That starts in January 2027 with a fixed capture jig, under the plan in [PREREG_2027.md](PREREG_2027.md).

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

Tests (from `app/`): `python -m pytest -q tests`, `npm test`, `npx playwright test`.

Datasets are not stored in this repository. MVTec AD and KolektorSDD2 are CC BY-NC-SA 4.0 (non-commercial); VisA is CC BY 4.0.

## Earlier history

The previous README, with the Phase 1 PatchCore results and the October–December 2026 prototype notes, is kept at [docs/archive/README_2026-12.md](docs/archive/README_2026-12.md).

## Credits

Built by Basavaraj A Naduvinamani, Joint Master's Degree in Data Science & Artificial Intelligence, IIT Madras and University of Birmingham. Under the guidance of Prof. Raghunathan Rengaswamy (primary guide; Center Head, WCTE, IIT Madras) and Dr. Samuel Montero Hernandez (secondary guide; School of Computer Science, University of Birmingham).

See [LICENSE](LICENSE) and [NOTICE](NOTICE).
