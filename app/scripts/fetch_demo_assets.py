"""Fetch or unpack the exact pinned release archive after checking every entry."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile
import urllib.request
import zipfile


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def install(archive: Path, expected: str, output: Path) -> None:
    if not re.fullmatch(r"[a-f0-9]{64}", expected) or sha256(archive) != expected:
        raise ValueError("Archive checksum does not match the release pin.")
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise ValueError("Choose a fresh destination for the verified pack.")
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".pack-") as temp:
        stage = Path(temp) / "verified"
        stage.mkdir()
        with zipfile.ZipFile(archive) as bundle:
            records = bundle.infolist()
            names = [item.filename for item in records]
            if (len(names) != len(set(names)) or sum(i.file_size for i in records) > 150_000_000
                    or any(not re.fullmatch(r"[a-z0-9][a-z0-9_.-]+", name) for name in names)):
                raise ValueError("Unexpected file in the demo pack.")
            manifest = json.loads(bundle.read("manifest.json"))
            if set(names) != set(manifest["files"]) | {"manifest.json"}:
                raise ValueError("Archive files differ from the manifest.")
            for name in names:
                target = stage / name
                with bundle.open(name) as source, target.open("wb") as out:
                    shutil.copyfileobj(source, out)
                if name != "manifest.json" and sha256(target) != manifest["files"][name]:
                    raise ValueError(f"Checksum failed for {name}.")
        stage.replace(output)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--lock", type=Path, default=Path(__file__).resolve().parents[1] / "demo_assets.lock.json")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "visurex_app/static/demo-pack")
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    lock = json.loads(args.lock.read_text(encoding="utf-8"))
    if args.archive:
        install(args.archive, lock["sha256"], args.output)
    elif lock["url"]:
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp) / "download.zip"
            with urllib.request.urlopen(lock["url"], timeout=60) as source, archive.open("wb") as out:
                shutil.copyfileobj(source, out)
            install(archive, lock["sha256"], args.output)
    else:
        parser.error("The owner must upload the verified pack and enter its release URL.")


if __name__ == "__main__":
    main()
