# Video rendering (v0.3 alpha)

The API now provides a real local MP4 output from an approved script.

1. Create a project in the dashboard.
2. Enter a script (or use an optional Ollama provider).
3. Review content for accuracy and copyright.
4. Approve the script.
5. Click **Render approved script**.
6. Refresh jobs and download the MP4 and PNG thumbnail.

Render endpoints:
- `POST /api/v1/projects/{id}/renders` (202)
- `GET /api/v1/projects/{id}/renders`
- `GET /api/v1/render-jobs/{id}`
- `GET /api/v1/render-jobs/{id}/video`
- `GET /api/v1/render-jobs/{id}/thumbnail`

Implementation: original slide images made with Pillow and fonts, optionally narrated by local espeak-ng, assembled with FFmpeg.
No generative visuals, stock footage, timeline editing, music, publishing, or AI quality assurance yet.

Current background jobs run using FastAPI BackgroundTasks, not distributed workers.
**Not suitable for production or multiple concurrent users.** Introduce Celery/Valkey, queue limits,
job leases, resource quotas, authentication, migrations and object storage before SaaS deployment.

## Flutter development
`apps/mobile` contains Dart UI logic and dependencies, not generated native
Android/iOS projects. Run `flutter create --project-name creatorflow_mobile .`
inside `apps/mobile`, then `flutter pub get`. Android emulators use `10.0.2.2`
for the host API. For Android development over HTTP, configure cleartext
network access only on debug builds; production must use HTTPS.

## Local commands
`docker compose up --build`
Then open localhost:3000 and localhost:8000/docs.
