# CreatorFlow AI — Video Automation

AI creator platform under development. A working starter with a FastAPI backend, persistent projects and editable scripts, a Next.js dashboard and a Flutter UI starter is available as a source archive in the development conversation.

Features implemented in starter: project records stored in SQLite or PostgreSQL; outline templates; optional local Ollama script generation; manual script editing; human approval; API tests. Video rendering, publishing, authentication and billing are still planned.

## Local startup

```bash
cp .env.example .env
docker compose up --build
```

**Important:** Do not expose the current API publicly; authentication and tenant isolation are not implemented yet.
