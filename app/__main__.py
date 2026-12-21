import argparse
import os

import uvicorn

parser = argparse.ArgumentParser()
parser.add_argument("command", choices=["serve"])
parser.add_argument("--host", default="127.0.0.1")
parser.add_argument("--port", type=int, default=8000)
args = parser.parse_args()
uvicorn.run("app.main:app", host=args.host, port=args.port,
            proxy_headers=os.environ.get("VISUREX_BEHIND_PROXY") == "1")
