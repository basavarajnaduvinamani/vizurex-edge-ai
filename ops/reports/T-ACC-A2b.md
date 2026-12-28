# A2b: incomplete within35minute cap

{
  "phase": "A2b",
  "status": "INCOMPLETE_TIMEBOX",
  "completed_rows": 2,
  "required_rows": 36,
  "completed_keys": [
    [
      "candle",
      0
    ],
    [
      "candle",
      1
    ]
  ],
  "deadline_epoch": 1798426158,
  "eligible_for_selection": false,
  "macro_auroc": null,
  "reason": "Strict35minute deadline raised during exact greedy coreset; partial selection is not returned or scored",
  "finished_utc": "2026-12-28T02:49:51.339822+00:00",
  "source": "results/phaseA.csv",
  "checkpoints": "Local artifacts/accuracy-coresets; exact min-dist and selected indices retained,not a completed model"
}

Finished scalar rows and per-image scores are retained as partial records. No full-shot macro or winner claim. Exact resumable coreset state remains local; no extension of this task timebox. Continue A3 from the best completed eligible A1 backbone.
