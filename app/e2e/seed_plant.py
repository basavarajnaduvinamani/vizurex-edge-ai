"""Seed only the isolated Playwright database before launching the plant server."""

from visurex_app.auth.pins import hash_pin
from visurex_app.db import SQLiteDatabase
from visurex_app.migrations import migrate
from visurex_app.repository import Repository
from visurex_app.settings import Settings

settings = Settings.from_env(mode="plant")
database = SQLiteDatabase(settings.data_dir / "visurex.sqlite")
migrate(database)
repository = Repository(database, settings.plant_id)
repository.add_user(name="Example inspector", role="inspector", pin_hash=hash_pin("2415"), actor_id=None)
repository.add_user(name="Example lead", role="lead", pin_hash=hash_pin("5124"), actor_id=None)
repository.add_user(name="Bench inspector", role="inspector", pin_hash=hash_pin("4125"), actor_id=None)
