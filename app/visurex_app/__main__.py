"""Command-line entry point for VisureX."""

import argparse

from .main import create_app
from .settings import Settings


def main() -> None:
    parser = argparse.ArgumentParser(prog="visurex")
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve")
    serve.add_argument("--mode", choices=("demo", "plant"))
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", default=8765, type=int)
    commands.add_parser("migrate")
    args = parser.parse_args()

    if args.command == "migrate":
        print("no migrations yet")
        return

    import uvicorn

    try:
        settings = Settings.from_env(mode=args.mode)
        app = create_app(settings)
    except ValueError as exc:
        parser.error(str(exc))
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
