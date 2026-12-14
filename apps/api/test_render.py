"""HTTP tests with a fake media renderer, no external binary requirements."""
from pathlib import Path
from uuid import uuid4
from fastapi.testclient import TestClient
from app.main import app
import app.render_routes as rr

client = TestClient(app)

def test_render_requires_approval():
    project = client.post("/api/v1/projects", json={"topic":"How video rendering works"}).json()
    response = client.post("/api/v1/projects/" + project["id"] + "/renders")
    assert response.status_code == 409

def test_render_job_and_download(monkeypatch, tmp_path):
    monkeypatch.setattr(rr, "MEDIA_DIR", tmp_path)
    def fake_render(pid, script, language, format):
        folder = tmp_path / str(pid)
        folder.mkdir(parents=True)
        (folder / "video.mp4").write_bytes(b"fake mp4 for an HTTP transport test")
        (folder / "thumbnail.png").write_bytes(b"fake png for an HTTP transport test")
        return {"duration_seconds":7, "narration":"none"}
    monkeypatch.setattr(rr, "render_video", fake_render)
    project = client.post("/api/v1/projects", json={"topic":"A new original Indian tech video"}).json()
    pid = project["id"]
    client.put(f"/api/v1/projects/{pid}/script", json={"content":"An original introduction, explanation, and conclusion for our video."})
    client.post(f"/api/v1/projects/{pid}/approve")
    created = client.post(f"/api/v1/projects/{pid}/renders")
    assert created.status_code == 202
    jobid = created.json()["id"]
    result = client.get(f"/api/v1/render-jobs/{jobid}")
    assert result.json()["status"] == "completed"
    assert client.get(f"/api/v1/render-jobs/{jobid}/video").status_code == 200
    assert len(client.get(f"/api/v1/projects/{pid}/renders").json()) >= 1
