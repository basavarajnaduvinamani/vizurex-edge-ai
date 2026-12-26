import re
from fastapi.testclient import TestClient
import pytest
from app.main import app


@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv("VISUREX_DB",str(tmp_path/"shell.sqlite"))
    return TestClient(app)


@pytest.mark.parametrize("route",["/results","/evidence"])
def test_shell_html(client,route):
    response=client.get(route)
    assert response.status_code==200
    assert "reviewer.css" in response.text
    assert not re.search(r"<style|style\s*=|<script(?![^>]*src)",response.text)
    nav=re.search(r'<nav class="main".*?</nav>',response.text,re.S).group()
    assert "/classic" not in nav


def test_reviewer_role_switch(client):
    assert client.post("/reviewer/enter",follow_redirects=False).headers["location"]=="/bench"
    assert client.get("/bench").status_code==200
    assert "Demo data, fictional factory" in client.get("/bench").text
    assert client.post("/reviewer/lot-book",follow_redirects=False).headers["location"]=="/register"
    assert client.get("/register").status_code==200
    assert "Meera" in client.get("/today").text
    response=client.post("/action/recipe-approve/W-12")
    assert response.status_code==409
