"""Alpha render endpoints. Jobs use FastAPI background tasks (single-process only)."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import DateTime, ForeignKey, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.main import Base, engine, ProjectRecord, find_script, require_project
from app.rendering import MEDIA_DIR, render_video

router = APIRouter(prefix="/api/v1", tags=["Video rendering"])

class RenderJob(Base):
    __tablename__ = "render_jobs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"))
    status: Mapped[str] = mapped_column(String(20))
    error: Mapped[str] = mapped_column(Text, default="")
    duration_seconds: Mapped[str] = mapped_column(String(30), default="")
    narration: Mapped[str] = mapped_column(String(50), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

# Create only the new table on alpha installations. Production uses Alembic.
RenderJob.__table__.create(engine, checkfirst=True)

def job_response(job: RenderJob) -> dict:
    return {
        "id": job.id,
        "project_id": job.project_id,
        "status": job.status,
        "error": job.error,
        "duration_seconds": float(job.duration_seconds or 0),
        "narration": job.narration,
        "video_url": f"/api/v1/render-jobs/{job.id}/video" if job.status == "completed" else None,
        "thumbnail_url": f"/api/v1/render-jobs/{job.id}/thumbnail" if job.status == "completed" else None,
    }

def do_render(job_id: str, project_id: str, script: str, language: str, format: str):
    with Session(engine) as session:
        job = session.get(RenderJob, job_id)
        if job is None:
            return
        job.status = "running"
        session.commit()
    try:
        result = render_video(UUID(project_id), script, language, format)
        with Session(engine) as session:
            job = session.get(RenderJob, job_id)
            job.status = "completed"
            job.duration_seconds = str(result["duration_seconds"])
            job.narration = result["narration"]
            session.commit()
    except Exception as exc:
        with Session(engine) as session:
            job = session.get(RenderJob, job_id)
            job.status = "failed"
            # Do not reveal OS commands, paths or exception content to anonymous clients.
            job.error = "Video rendering failed; check server logs."
            session.commit()
        import logging
        logging.getLogger(__name__).exception("Rendering job failed: %s", job_id)

@router.post("/projects/{project_id}/renders", status_code=202)
def create_render(project_id: UUID, background: BackgroundTasks):
    with Session(engine) as session:
        project = require_project(session, project_id)
        script = find_script(session, project_id)
        if project.status != "approved" or script is None:
            raise HTTPException(409, "Approve a saved script before rendering")
        if session.scalar(select(RenderJob).where(RenderJob.project_id == str(project_id), RenderJob.status.in_(("queued", "running")))):
            raise HTTPException(409, "A render is already in progress")
        job = RenderJob(id=str(uuid4()), project_id=str(project_id), status="queued", created_at=datetime.now(timezone.utc))
        session.add(job)
        session.commit()
        response = job_response(job)
        background.add_task(do_render, job.id, project.id, script.content, project.language, project.format)
        return response

@router.get("/projects/{project_id}/renders")
def list_renders(project_id: UUID):
    with Session(engine) as session:
        require_project(session, project_id)
        jobs = session.scalars(select(RenderJob).where(RenderJob.project_id == str(project_id)).order_by(RenderJob.created_at.desc())).all()
        return [job_response(j) for j in jobs]

@router.get("/render-jobs/{job_id}")
def get_render(job_id: UUID):
    with Session(engine) as session:
        job = session.get(RenderJob, str(job_id))
        if job is None:
            raise HTTPException(404, "Job not found")
        return job_response(job)

def media_response(job_id: UUID, filename: str, mime: str):
    with Session(engine) as session:
        job = session.get(RenderJob, str(job_id))
        if job is None or job.status != "completed":
            raise HTTPException(404, "Completed render not found")
        path = MEDIA_DIR / job.project_id / filename
        if not path.is_file():
            raise HTTPException(404, "Output file is missing")
        return FileResponse(path, media_type=mime, filename=filename)

@router.get("/render-jobs/{job_id}/video")
def download_video(job_id: UUID):
    return media_response(job_id, "video.mp4", "video/mp4")

@router.get("/render-jobs/{job_id}/thumbnail")
def download_thumbnail(job_id: UUID):
    return media_response(job_id, "thumbnail.png", "image/png")
