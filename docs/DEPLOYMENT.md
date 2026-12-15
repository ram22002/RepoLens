# RepoLens Deployment Guide

## Prerequisites
- Docker Engine & Docker Compose v2 (recommended), or Python 3.13+, Node.js 22+, and PostgreSQL 16+.
- A GitHub OAuth App configured at GitHub Developer Settings with:
  - Authorization callback URL: `https://<your-api-domain>/api/auth/github/callback`

## Environment Variables
Generate strong keys before deploying:
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```
Set `ENVIRONMENT=production`, `DATABASE_URL`, `SECRET_KEY`, `TOKEN_ENCRYPTION_KEY`, `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `GITHUB_REDIRECT_URI`, `FRONTEND_URL`, and `NEXT_PUBLIC_API_URL` in `.env`.

## Docker Compose Deployment
```bash
docker compose up -d --build
```
The backend container automatically runs `python -m alembic upgrade head` before starting `uvicorn`.

## Reverse Proxy (TLS)
Terminate HTTPS in front of `frontend:3000` and `backend:8000` (e.g. Nginx, Caddy, or Traefik) so `Secure` session cookies and OAuth callbacks operate over TLS.
