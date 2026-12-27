# The original demo sign-in remains at /welcome.
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from visurex_app import __version__
from visurex_app.main import create_app
from visurex_app.settings import Settings


@pytest.mark.parametrize("mode", ["demo", "plant"])
def test_healthz(mode, tmp_path):
    with TestClient(create_app(Settings(mode=mode, data_dir=tmp_path)), base_url="http://localhost") as client:
        response = client.get("/healthz")
        assert response.status_code == 200
        assert response.json() == {"ok": True, "mode": mode, "version": __version__}
        path = tmp_path / "demo" if mode == "demo" else tmp_path
        assert (path / "visurex.sqlite").is_file()
        if mode == "demo":
            assert client.get("/welcome").status_code == 200


@pytest.mark.parametrize("mode", [None, "invalid"])
def test_mode_from_env(monkeypatch, mode):
    if mode is None:
        monkeypatch.delenv("VISUREX_MODE", raising=False)
    else:
        monkeypatch.setenv("VISUREX_MODE", mode)
    with pytest.raises(ValueError, match="VISUREX_MODE"):
        Settings.from_env()


def test_plant_refuses_public_host():
    client = TestClient(create_app(Settings(mode="plant")))
    assert client.get("/healthz", headers={"Host": "visualx.demo.vrsl.in"}).status_code in (400, 403)


def test_no_torch_on_import():
    subprocess.run(
        [sys.executable, "-c", "import sys; import visurex_app.main; assert 'torch' not in sys.modules"],
        check=True,
    )
