# RepoLens

[![RepoLens CI](https://github.com/ram22002/RepoLens/actions/workflows/ci.yml/badge.svg)](https://github.com/ram22002/RepoLens/actions/workflows/ci.yml)
![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-009688?logo=fastapi&logoColor=white)
![Next.js 15](https://img.shields.io/badge/Next.js-15-000000?logo=nextdotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)

**RepoLens** is an open-source GitHub repository analytics, engineering intelligence, and health-scoring platform built with **Next.js (TypeScript)**, **Tailwind CSS**, **Recharts**, **Python FastAPI**, **PostgreSQL**, and **SQLAlchemy**.

---

## Screenshots

| Repository Analytics & Engineering Insights | Health Score, Governance & Releases |
|---|---|
| ![Repository Analytics](docs/screenshots/repo-analytics.png) | ![Health & Documentation](docs/screenshots/repo-health-docs.png) |

| Search-First Explorer (Dark Theme) | Side-by-Side Repository Comparison |
|---|---|
| ![Explorer Dark](docs/screenshots/landing-dark.png) | ![Repository Comparison](docs/screenshots/compare.png) |

---

## Key Capabilities

- **Search-First Repository Explorer**: Search public GitHub repositories with sorting, pagination, and live API quota visibility, or jump directly to `owner/repo`.
- **Repository Intelligence & Deterministic Insights**: Automated risk and velocity signals covering commit acceleration, maintainer concentration, PR turnaround, release cadence, and documentation gaps.
- **Commit & Release Analytics**: Interactive `4w / 12w / 26w` commit activity charts, recent commits, and release cadence tracking.
- **Contributor & Bus Factor Metrics**: Non-bot contributor share breakdown and 50%-threshold bus factor calculation.
- **Issue & Pull Request Analytics**: Median issue close time, PR merge rate, median PR merge time, and label breakdown.
- **Transparent Health Scoring (0–100)**: Deterministic rubric across Maintenance Freshness, Commit Velocity, Bus Factor, PR/Issue Responsiveness, and Documentation/Governance.
- **Side-by-Side Comparison**: Compare 2–3 repositories across health, velocity, bus factor, and maintenance metrics.
- **GitHub OAuth, Bookmarks & Notes**: Encrypted OAuth token storage (`PyNaCl SecretBox`), signed `HttpOnly` session cookies, saved repositories with editable engineering notes, and synced preferences.
- **CSV & PDF Export**: Downloadable CSV and pure-Python PDF 1.4 reports.

---

## Quick Start (Docker)

1. Copy `.env.example` to `.env` and configure `SECRET_KEY` (and optional `GITHUB_CLIENT_ID` / `GITHUB_CLIENT_SECRET`):
   ```bash
   cp .env.example .env
   ```
2. Start PostgreSQL, FastAPI backend, and Next.js frontend:
   ```bash
   docker compose up --build
   ```
3. Open `http://localhost:3000` (interactive OpenAPI docs at `http://localhost:8000/docs`).

## Local Development (Without Docker)

### Backend
```bash
cd backend
pip install -r requirements.txt
python -m alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Running Tests
```bash
# Backend unit & integration tests
cd backend
python -m pytest -v

# Frontend typecheck, build & Playwright E2E
cd frontend
npm run typecheck
npm run build
npm run test:e2e
```

## Documentation
- [Architecture](docs/ARCHITECTURE.md)
- [API Reference](docs/API.md)
- [Security](docs/SECURITY.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
