# Installation & Deployment Guide

## 1. Local Development (SQLite + Local Ollama)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
PYTHONPATH=. alembic upgrade head
```

Start Ollama on macOS:
```bash
ollama pull llama3.2:3b
ollama serve
```

Start Backend & Frontend:
```bash
PYTHONPATH=. uvicorn backend.main:app --reload --port 8000
cd frontend && npm install && npm run dev
```

## 2. Docker Compose Deployment (PostgreSQL + Backend + Frontend)
Set required environment variables (especially `JWT_SECRET_KEY` and `POSTGRES_PASSWORD`):
```bash
export JWT_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
export POSTGRES_PASSWORD="your-strong-db-password"
docker compose up --build
```

### Ollama Networking from Docker (macOS & Linux)
- **macOS / Windows Docker Desktop**: Ollama runs on the host machine at `localhost:11434`. Inside `docker-compose.yml`, `OLLAMA_BASE_URL` is configured as `http://host.docker.internal:11434`.
- **Linux**: `extra_hosts: ["host.docker.internal:host-gateway"]` is configured in `docker-compose.yml`; ensure Ollama listens on `0.0.0.0:11434` (`OLLAMA_HOST=0.0.0.0:11434 ollama serve`).
