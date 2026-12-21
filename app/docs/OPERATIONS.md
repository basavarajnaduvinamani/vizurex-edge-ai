# Plant backup and restore

Choose a dedicated plant data folder and a separate backup disk. Keep the database
and its WAL sidecars together while the service is running. The backup command uses
SQLite's online backup API and records a checksum, migration version, and table counts.

## Local setup and backup

1. Install using the plant instructions in [the app README](../README.md).
2. Set VISUREX_DATA_DIR to the plant folder. If using the Backups page, set
   VISUREX_BACKUP_DIR to the same snapshot directory you supply to the CLI.
3. Run `python -m visurex_app backup --to E:\VisureX-db`.
4. Run `app/scripts/backup_images.ps1 -DataDir C:\VisureX -UsbRoot E:\`
   to mirror images. The script checks that its destination is a dedicated
   VisureX folder on a separate drive.
5. Run `app/scripts/schedule_backup.ps1 -DataDir C:\VisureX -UsbRoot E:\`
   on the designated PC to register the 01:30 task. Run it once from Task
   Scheduler and check the manifest and image log before leaving it unattended.

## Restore drill

1. Record the expected table counts from a snapshot and choose a separate drill directory.
2. Stop the drill server or leave it stopped. Set VISUREX_DATA_DIR to the drill directory.
3. Run `python -m visurex_app restore --from <snapshot.sqlite>` and confirm the path.
   The manifest must accompany the file. The CLI checks SHA-256, migrates the restored
   copy, and preserves the previous database when there is one.
4. Compare table counts and open a known lot in the drill server. Record the completed
   drill from **Backups** on the actual plant PC.
5. For a configured Windows service, `restore.ps1` can stop the service, perform the
   same restore and restart it. With terminal startup, stop the server yourself first.

For the private LAN use `start_plant.ps1` with the plant PC's RFC1918 IPv4 address,
and set VISUREX_SECRET_KEY in the startup process. This LAN mode does not expose
the app through Vercel. Use the plant network under its local access controls.

## Public demo on Vercel

Use the existing VisureX project and `visurex-demo.vercel.app` domain. Stage
the candidate with `app/stage_vercel.py` as described in the app README.
Check the linked project, then publish only once the full-run deployment gate
has passed and after the presentation window. The generated candidate serves
the factory demo from the ASGI entry point and the original scorer at `/classic`.

Open the live root, `/welcome`, `/healthz` and `/classic/`. Run **Live demo
check** manually from GitHub Actions. Enable the scheduled check by setting
the repository variable `VISUREX_LIVE_CHECK_ENABLED` to `true` after the
new endpoints are live. The repository does not need a new domain or DNS entry.

## Plant scoring setup

Install the CUDA dependencies from `requirements-plant-gpu-lock.txt` on the
plant PC. Provide one directory under `VISUREX_DATA_DIR/recipes` per approved
recipe. Its name is the SHA-256 of its `manifest.json`. The manifest supplies
`model`, `files` as filename-to-SHA-256 entries, and ordered `variants`.
Each variant contains `size`, `weights`, `bank`, `threshold` and
`likely_threshold`. The bank holds saved reference patch features in NumPy
format. Weights are local state dictionaries for that variant. Use a separate
bank and frozen thresholds for each resolution.

Use the [replay script](../scripts/time_pedal_to_tag.py) with the approved
recipe ID, version and view. Replay checks the worker only. Measure physical
pedal-to-tag latency at the actual bench before enabling assistance.
