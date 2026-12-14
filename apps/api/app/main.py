"""CreatorFlow v0.2: persistence, scripts, review, optional self-hosted Ollama."""
import os
from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import DateTime, ForeignKey, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

url = os.getenv("DATABASE_URL", "sqlite:///./creatorflow.db")
engine = create_engine(url, connect_args={"check_same_thread": False} if url.startswith("sqlite") else {}, pool_pre_ping=True)

class Base(DeclarativeBase):
    pass

class ProjectRecord(Base):
    __tablename__ = "projects"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    topic: Mapped[str] = mapped_column(String(300))
    language: Mapped[str] = mapped_column(String(60))
    format: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

class ScriptRecord(Base):
    __tablename__ = "scripts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), unique=True)
    content: Mapped[str] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(String(100))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

Base.metadata.create_all(engine)  # Local alpha only; migrate with Alembic before production.
app = FastAPI(title="CreatorFlow AI API", version="0.2.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_methods=["GET","POST","PUT"], allow_headers=["Content-Type"])

class Format(str, Enum):
    short = "short"
    long = "long"

class ProjectInput(BaseModel):
    topic: str = Field(min_length=5, max_length=300)
    language: str = Field(default="Hindi", min_length=2, max_length=60)
    format: Format = Format.short

class Project(ProjectInput):
    id: UUID
    status: str
    created_at: datetime

class ScriptInput(BaseModel):
    content: str = Field(min_length=20, max_length=50000)

class Script(ScriptInput):
    id: UUID
    project_id: UUID
    provider: str
    updated_at: datetime

def require_project(session: Session, pid: UUID):
    project = session.get(ProjectRecord, str(pid))
    if project is None:
        raise HTTPException(404, "Project not found")
    return project

def as_project(p):
    return Project(id=p.id, topic=p.topic, language=p.language, format=p.format, status=p.status, created_at=p.created_at)

def as_script(s):
    return Script(id=s.id, project_id=s.project_id, content=s.content, provider=s.provider, updated_at=s.updated_at)

def find_script(session, pid):
    return session.scalar(select(ScriptRecord).where(ScriptRecord.project_id == str(pid)))

@app.get("/health")
def health():
    return {"status": "ok", "service": "creatorflow-api"}

@app.get("/api/v1/projects", response_model=list[Project])
def list_projects():
    with Session(engine) as session:
        return [as_project(x) for x in session.scalars(select(ProjectRecord).order_by(ProjectRecord.created_at.desc())).all()]

@app.post("/api/v1/projects", response_model=Project, status_code=201)
def create_project(payload: ProjectInput):
    with Session(engine) as session:
        p = ProjectRecord(id=str(uuid4()), topic=payload.topic.strip(), language=payload.language, format=payload.format.value, status="draft", created_at=datetime.now(timezone.utc))
        session.add(p)
        session.commit()
        return as_project(p)

@app.get("/api/v1/projects/{pid}", response_model=Project)
def get_project(pid: UUID):
    with Session(engine) as session:
        return as_project(require_project(session, pid))

@app.post("/api/v1/projects/{pid}/outline")
def outline(pid: UUID):
    with Session(engine) as session:
        p = require_project(session, pid)
        return {"project_id":pid, "generated_by":"template", "requires_review":True, "sections":[f"Hook: Why does {p.topic} matter?", f"Background for {p.topic}", "Three claims to fact-check", "Examples and insights", "Conclusion"]}

@app.get("/api/v1/projects/{pid}/script", response_model=Script)
def get_script(pid: UUID):
    with Session(engine) as session:
        require_project(session, pid)
        record = find_script(session, pid)
        if record is None:
            raise HTTPException(404, "Script not found")
        return as_script(record)

def save_record(session, project, content, provider):
    record = find_script(session, UUID(project.id))
    if record is None:
        record = ScriptRecord(id=str(uuid4()), project_id=project.id, content=content, provider=provider, updated_at=datetime.now(timezone.utc))
        session.add(record)
    else:
        record.content, record.provider, record.updated_at = content, provider, datetime.now(timezone.utc)
    project.status = "review"
    session.commit()
    return as_script(record)

@app.put("/api/v1/projects/{pid}/script", response_model=Script)
def save_script(pid: UUID, payload: ScriptInput):
    with Session(engine) as session:
        p = require_project(session, pid)
        if p.status == "approved":
            raise HTTPException(409, "Approved script is locked")
        return save_record(session, p, payload.content, "manual")

@app.post("/api/v1/projects/{pid}/generate-script", response_model=Script)
async def generate_script(pid: UUID):
    with Session(engine) as session:
        p = require_project(session, pid)
        if p.status == "approved":
            raise HTTPException(409, "Approved script is locked")
        endpoint = os.getenv("OLLAMA_URL")
        if not endpoint:
            raise HTTPException(503, "Set OLLAMA_URL to enable local AI generation.")
        model = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
        prompt = f"Write an original {p.language} {p.format} video script on {p.topic}. Mark claims that require source verification. Include hook, scenes and conclusion."
        try:
            async with httpx.AsyncClient(timeout=120) as client:
                r = await client.post(endpoint.rstrip("/") + "/api/generate", json={"model":model,"prompt":prompt,"stream":False})
                r.raise_for_status()
                content = r.json()["response"].strip()
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            raise HTTPException(502, f"AI generation failed: {type(exc).__name__}") from exc
        if len(content) < 20:
            raise HTTPException(502, "AI response too short")
        return save_record(session, p, content, "ollama:" + model)

@app.post("/api/v1/projects/{pid}/approve", response_model=Project)
def approve(pid: UUID):
    with Session(engine) as session:
        p = require_project(session, pid)
        if find_script(session, pid) is None:
            raise HTTPException(409, "Script is required before approval")
        p.status = "approved"
        session.commit()
        return as_project(p)

@app.post("/api/v1/projects/{pid}/reopen", response_model=Project)
def reopen(pid: UUID):
    with Session(engine) as session:
        p = require_project(session, pid)
        p.status = "review"
        session.commit()
        return as_project(p)

# Import after shared models have been defined. This registers render routes.
from app.render_routes import router as render_router
app.include_router(render_router)
