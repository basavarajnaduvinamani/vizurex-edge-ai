"""Command-line entry point for VisureX."""

import argparse
from getpass import getpass

from . import audit
from .auth.pins import hash_pin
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
    init_user = commands.add_parser("init-user", help="Create the first local setup user")
    init_user.add_argument("--name", required=True)
    args = parser.parse_args()

    try:
        settings = Settings.from_env(mode="plant" if args.command == "init-user" else args.mode)
        if args.command == "init-user":
            database = SQLiteDatabase(settings.data_dir / "visurex.sqlite")
            migrate(database)
            encoded = hash_pin(getpass("Setup user PIN: "))
            if not args.name.strip():
                raise ValueError("Use a non-empty name")
            with database.transaction() as conn:
                if conn.execute("SELECT 1 FROM user WHERE plant_id=?", (settings.plant_id,)).fetchone():
                    raise ValueError("The plant already has users")
                cursor = conn.execute(
                    "INSERT INTO user (plant_id,name,role,pin_hash) VALUES (?,?,'setup',?)",
                    (settings.plant_id, args.name.strip(), encoded),
                )
                audit.record(conn, settings.plant_id, None, "add", "user", cursor.lastrowid, {"role": "setup"})
            print("Setup user created")
            return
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
