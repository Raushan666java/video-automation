"""Actual encoder smoke test; runs in GitHub Actions with FFmpeg installed."""
import shutil
from uuid import uuid4
import pytest
from app import rendering

@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg not installed")
def test_real_video_render(tmp_path, monkeypatch):
    monkeypatch.setattr(rendering, "MEDIA_DIR", tmp_path)
    pid = uuid4()
    output = rendering.render_video(
        pid,
        "This is an original demo video. This is the second scene. "
        "The application generates a real MP4 using slides and offline tools.",
        "English",
        "short",
    )
    assert output["resolution"] == "720x1280"
    assert (tmp_path / str(pid) / "video.mp4").stat().st_size > 1000
    assert (tmp_path / str(pid) / "thumbnail.png").stat().st_size > 1000
    assert output["duration_seconds"] > 0
