from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    assert client.get("/health").json()["status"] == "ok"

def test_create_list_and_outline():
    response = client.post("/api/v1/projects", json={"topic":"How businesses make money"})
    assert response.status_code == 201
    pid = response.json()["id"]
    assert client.get("/api/v1/projects/"+pid).status_code == 200
    assert any(x["id"]==pid for x in client.get("/api/v1/projects").json())
    assert client.post(f"/api/v1/projects/{pid}/outline").json()["requires_review"] is True

def test_approval_gate():
    pid = client.post("/api/v1/projects", json={"topic":"Indian AI startups explained"}).json()["id"]
    assert client.post(f"/api/v1/projects/{pid}/approve").status_code == 409
    assert client.put(f"/api/v1/projects/{pid}/script", json={"content":"This is an example script that needs a factual review."}).status_code == 200
    assert client.post(f"/api/v1/projects/{pid}/approve").json()["status"] == "approved"
    assert client.put(f"/api/v1/projects/{pid}/script", json={"content":"An attempted edit after project approval."}).status_code == 409
    assert client.post(f"/api/v1/projects/{pid}/reopen").json()["status"] == "review"

def test_invalid():
    assert client.post("/api/v1/projects", json={"topic":"abc"}).status_code == 422

def test_missing_ollama(monkeypatch):
    monkeypatch.delenv("OLLAMA_URL", raising=False)
    pid = client.post("/api/v1/projects", json={"topic":"Test local AI generation"}).json()["id"]
    assert client.post(f"/api/v1/projects/{pid}/generate-script").status_code == 503
