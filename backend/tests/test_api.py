import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["status"] == "ok" and "proximos_jogos" in corpo["tools"]


def test_chat_modo_demo_e_sessao():
    r1 = client.post("/chat", json={"message": "Quem está no elenco?"})
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["demo_mode"] is True and d1["tools_used"] == ["elenco"] and d1["session_id"]
    r2 = client.post("/chat", json={"message": "oi", "session_id": d1["session_id"]})
    assert r2.json()["session_id"] == d1["session_id"]


def test_chat_valida_entrada():
    assert client.post("/chat", json={"message": ""}).status_code == 422
    assert client.post("/chat", json={"message": "x" * 1001}).status_code == 422
