# Owner1000ms resume checkpoint

{
  "status": "PARTIAL_DEADLINE",
  "recorded_utc": "2026-12-28T07:49:07.908401+00:00",
  "freeze_commit": "e3df2d1ed99bb715f14cac0b49c4e00e6eb99eb1",
  "config_sha256": "59106411e0db69a050ca5804730dd38f33e2cf178edb1a461cf621e2254b0b7e",
  "latency_bar_ms": 1000,
  "gate_remeasured": false,
  "datasets": {
    "visa": {
      "status": "COMPLETE",
      "completed_categories": 12,
      "missing": []
    },
    "mvtec": {
      "status": "PARTIAL",
      "completed_categories": 9,
      "missing": [
        "screw",
        "tile",
        "toothbrush",
        "transistor",
        "wood",
        "zipper"
      ]
    },
    "ksdd2": {
      "status": "NOT_RUN",
      "completed_categories": 0,
      "missing": [
        "ksdd2"
      ]
    },
    "mvtec_ad2": {
      "status": "NOT_RUN",
      "completed_categories": 0,
      "missing": []
    }
  },
  "inflight_markers": [
    "results\\phaseB\\59106411e0db69a050ca5804730dd38f33e2cf178edb1a461cf621e2254b0b7e\\mvtec\\screw\\calibration\\32e0dfadca2a451206ef94e22cff59b0965bf9e05ca1990a54d2f35b9b2dc765.inflight.json"
  ],
  "resume_command": "& 'C:/Users/Viraj/OneDrive/Desktop/vizurex-edge-ai/development/.venv-fewshot/Scripts/python.exe' -u -B experiments/2026-12-28-accuracy/run_all.py --resume --skip-a3 --visa-root 'C:/Users/Viraj/OneDrive/Desktop/vizurex-edge-ai/development/artifacts/bottle-worktree/artifacts/visa-download/extracted' --mvtec-root 'C:/Users/Viraj/OneDrive/Desktop/vizurex-edge-ai/development/data/raw/mvtec_ad' --ksdd2-root 'C:/Users/Viraj/OneDrive/Desktop/vizurex-edge-ai/development/artifacts/ksdd2-download/extracted'",
  "required_environment": {
    "TORCH_HOME": "C:/Users/Viraj/OneDrive/Desktop/vizurex-edge-ai/development/artifacts/accuracy-torch",
    "VISUREX_DINOV2_SOURCE": "C:/Users/Viraj/OneDrive/Desktop/vizurex-edge-ai/development/artifacts/dinov2-official"
  },
  "resume_caution": "If any in-flight marker exists,stop and audit it; never delete it to silently repeat uncertain inference. No full MVTec macro claim;partial macro is over counted completed categories only. Pixel analysis pending. AD2 omitted by owner;production HOLD."
}

Strongest result: committed freeze preceded everyH/Bscore;VisAHcomplete.
Weakest gap: MVTecpartial andKSDD2notrun at ownerdeadline;pixelmetrics pending.
Next: audit any interrupted marker,then resume saved work without rescoring completed images.
