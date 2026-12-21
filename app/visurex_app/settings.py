"""Startup settings for the local demo and private plant application."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, cast

Mode = Literal["demo", "plant"]


@dataclass(frozen=True)
class Settings:
    mode: Mode
    data_dir: Path = Path("data")
    secret_key: str = field(default="", repr=False)
    public_host: str = ""
    plant_id: str = "plant-1"
    engine: str = ""

    @classmethod
    def from_env(cls, mode: str | None = None) -> "Settings":
        mode = mode if mode is not None else os.environ.get("VISUREX_MODE")
        if mode not in ("demo", "plant"):
            raise ValueError("VISUREX_MODE must be demo or plant")
        return cls(
            mode=cast(Mode, mode),
            data_dir=Path(os.environ.get("VISUREX_DATA_DIR", "data")),
            secret_key=os.environ.get("VISUREX_SECRET_KEY", ""),
            public_host=os.environ.get("VISUREX_PUBLIC_HOST", ""),
            plant_id=os.environ.get("VISUREX_PLANT_ID", "plant-1"),
            engine=os.environ.get("VISUREX_ENGINE", ""),
        )
