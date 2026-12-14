# CreatorFlow AI — video-automation

**v0.3 alpha:** Self-hosted creator platform with a FastAPI backend, Next.js web app and Flutter mobile starter.

## Current capabilities
- Persistent video projects (SQLite or PostgreSQL)
- Hindi, Hinglish, English project settings
- Script editing, optional Ollama generation, review and approval
- **Actual MP4 slide-video rendering** with FFmpeg and optional offline espeak-ng narration
- Thumbnail output, render status, downloads from web dashboard
- Flutter project creation/listing against the backend API
- Automated HTTP tests and GitHub Actions

## Start locally
```bash
cp .env.example .env
docker compose up --build
```
Web: http://localhost:3000 · API docs: http://localhost:8000/docs

See [video rendering guide](docs/VIDEO_RENDERING.md).

## Important limitations
This is development software. **Do not deploy publicly or connect real customer data.**
Authentication, tenant isolation, migration management, security controls, social publishing,
fully automated research, stock footage, commercial TTS and billing are not implemented.
Current render workers run inside the API process.

The project is a foundation, **not** a production-ready faceless YouTube automation platform.
