"""Command-line entry point for VisureX."""

import argparse

from .db import SQLiteDatabase
from .main import create_app
from .migrations import migrate
from .settings import Settings


def main() -> None:
    parser = argparse.ArgumentParser(prog="visurex")
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve")
    serve.add_argument("--mode", choices=("demo", "plant"))
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", default=8765, type=int)
    migrate_command = commands.add_parser("migrate")
    migrate_command.add_argument("--mode", choices=("demo", "plant"))
    args = parser.parse_args()

    try:
        settings = Settings.from_env(mode=args.mode)
        if args.command == "migrate":
            version = migrate(SQLiteDatabase(settings.data_dir / "visurex.sqlite"))
            print(f"Schema version {version}")
            return
        app = create_app(settings)
    except ValueError as exc:
        parser.error(str(exc))
    import uvicorn

    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
