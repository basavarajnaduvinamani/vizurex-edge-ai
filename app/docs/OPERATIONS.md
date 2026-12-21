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
