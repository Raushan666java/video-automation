# Architecture
Monorepo: Next.js web; Flutter mobile starter; FastAPI API; SQLAlchemy with SQLite or PostgreSQL.
HTTP endpoints are in `apps/api/app/main.py`. Projects and scripts persist in the database.
Scripts require manual review and explicit approval. Ollama is optional and never implicitly invoked.
Future work: identity, tenant isolation, migrations, asynchronous rendering, social platform OAuth and metrics.
