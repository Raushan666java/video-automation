"""Video rendering for CreatorFlow alpha. Produces original slide videos locally.

Requires ffmpeg, ffprobe, Pillow and fonts-noto-core. Not a stock-footage
or generative-image system. Source text is user-supplied and must be reviewed.
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
import wave
from pathlib import Path
from uuid import UUID

from PIL import Image, ImageDraw, ImageFont

MEDIA_DIR = Path(os.getenv("MEDIA_DIR", "/tmp/creatorflow-media")).resolve()
FONT_PATH = os.getenv("FONT_PATH", "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf")
FONT_FALLBACK = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

def _run(command: list[str], *, input_text: str | None = None, timeout: int = 240):
    return subprocess.run(command, input=input_text, text=True, capture_output=True, timeout=timeout, check=True)

def _font(size: int, language: str):
    path = FONT_PATH if language.lower() in ("hindi", "hinglish", "marathi", "nepali") and Path(FONT_PATH).exists() else FONT_FALLBACK
    return ImageFont.truetype(path, size)

def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int):
    lines: list[str] = []
    current = ""
    for word in text.split():
        proposed = f"{current} {word}".strip()
        if draw.textbbox((0, 0), proposed, font=font)[2] > max_width and current:
            lines.append(current)
            current = word
        else:
            current = proposed
    if current:
        lines.append(current)
    return lines[:16]

def _create_slide(text: str, path: Path, *, language: str, index: int, total: int, width: int, height: int):
    img = Image.new("RGB", (width, height), (12, 17, 34))
    d = ImageDraw.Draw(img)
    title_font = _font(50 if width > height else 47, language)
    small_font = _font(24, "English")
    d.rounded_rectangle((30, 30, width - 30, height - 30), 35, outline=(75, 56, 141), width=3)
    d.text((72, 65), "CREATORFLOW AI", font=small_font, fill=(183, 155, 255))
    lines = _wrap(d, text, title_font, width - 150)
    spacing = 20
    line_h = 65
    top = max(150, (height - len(lines) * (line_h + spacing)) // 2)
    for i, line in enumerate(lines):
        d.text((75, top + i * (line_h + spacing)), line, font=title_font, fill=(245, 246, 255))
    d.text((72, height - 93), f"{index} / {total}    •    ORIGINAL CONTENT", font=small_font, fill=(157, 172, 200))
    img.save(path)

def _segments(script: str, max_segments: int = 10) -> list[str]:
    # Limit render work and avoid very long unreviewed scripts.
    clean = re.sub(r"\s+", " ", script).strip()[:3500]
    parts = [p.strip() for p in re.split(r"(?<=[.!?।])\s+", clean) if p.strip()]
    if not parts:
        return [clean]
    chunks: list[str] = []
    for p in parts:
        if len(chunks) < max_segments and (not chunks or len(chunks[-1]) >= 230):
            chunks.append(p)
        else:
            chunks[-1] += " " + p
    return chunks[:max_segments]

def _wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as f:
        return f.getnframes() / f.getframerate()

def render_video(project_id: UUID, script: str, language: str, format: str) -> dict:
    """Render MP4 + thumbnail, returning file paths and duration.

    A real media artifact is produced. Narration is optional: when espeak-ng is
    not available, generated video has no narration and metadata says so.
    """
    portrait = format == "short"
    width, height = (720, 1280) if portrait else (1280, 720)
    segments = _segments(script)
    folder = MEDIA_DIR / str(project_id)
    folder.mkdir(parents=True, exist_ok=True)
    mp4 = folder / "video.mp4"
    thumbnail = folder / "thumbnail.png"
    with tempfile.TemporaryDirectory(prefix="creatorflow-") as tmp:
        work = Path(tmp)
        slides = []
        for idx, segment in enumerate(segments, 1):
            png = work / f"slide{idx:03d}.png"
            _create_slide(segment, png, language=language, index=idx, total=len(segments), width=width, height=height)
            slides.append(png)
        thumbnail.write_bytes(slides[0].read_bytes())
        audio = work / "narration.wav"
        narration = "none"
        try:
            voice = "hi" if language.lower() in ("hindi", "hinglish") else "en"
            # espeak receives script over stdin; no shell interpolation.
            _run(["espeak-ng", "-v", voice, "-s", "135", "--stdin", "-w", str(audio)], input_text=script[:3500], timeout=120)
            if audio.exists() and audio.stat().st_size > 1024:
                narration = f"espeak-ng:{voice}"
        except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            pass
        estimated = max(5.0 * len(slides), len(script.split()) / 2.2)
        duration = max(estimated, _wav_duration(audio) if narration != "none" else 0.0)
        per_slide = min(35.0, max(4.0, duration / len(slides)))
        manifest = work / "slides.txt"
        # paths are generated by this process in a temporary folder
        manifest.write_text("".join(f"file '{s.as_posix()}'\nduration {per_slide:.3f}\n" for s in slides) + f"file '{slides[-1].as_posix()}'\n")
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-safe", "0", "-f", "concat", "-i", str(manifest)]
        if narration != "none":
            cmd += ["-i", str(audio), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-shortest"]
        else:
            cmd += ["-an"]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", "24", "-movflags", "+faststart", str(mp4)]
        _run(cmd, timeout=600)
    if not mp4.exists() or mp4.stat().st_size == 0:
        raise RuntimeError("Renderer failed to produce an MP4")
    return {"video_path": str(mp4), "thumbnail_path": str(thumbnail), "duration_seconds": round(per_slide * len(segments), 1), "narration": narration, "resolution": f"{width}x{height}"}
