# RepoLens

**RepoLens** is an open-source GitHub repository analytics and health-scoring platform built with **Next.js (TypeScript)**, **Tailwind CSS**, **Recharts**, **Python FastAPI**, **PostgreSQL**, and **SQLAlchemy**.

## Features

- **Search-First Repository Explorer**: Search public GitHub repositories with sorting, pagination, and rate-limit visibility, or jump directly to `owner/repo`.
- **Repository Overview & Commit Analytics**: 26-week commit activity trends, 4-week / 12-week velocity, and recent commits.
- **Contributor & Bus Factor Insights**: Non-bot contributor distribution and 50%-threshold bus factor calculation.
- **Language Distribution**: Byte-weighted language breakdown with interactive charts.
- **Issue & Pull Request Analytics**: Median issue close time, PR merge rate, median PR merge time, and label distribution.
- **Transparent Health Scoring (0–100)**: Deterministic rubric across Maintenance Freshness, Commit Velocity, Bus Factor, PR/Issue Responsiveness, and Documentation/Governance.
- **Documentation & Governance Checks**: Automated detection of `README.md` structure (install/usage headings), `LICENSE`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `.github/workflows`, and issue/PR templates.
- **Side-by-Side Repository Comparison**: Compare 2–3 repositories across key health and velocity metrics.
- **GitHub OAuth, Saved Repositories & Preferences**: Encrypted OAuth token storage (`PyNaCl SecretBox`), signed `HttpOnly` session cookies, saved bookmarks, and synced theme/timeframe preferences.
- **CSV & PDF Export**: Real downloadable CSV and PDF 1.4 analytics reports.
- **Accessible Dark & Light Themes**: Responsive sidebar + mobile drawer, skeleton loaders, empty/error states.

## Quick Start (Docker)

1. Copy `.env.example` to `.env` and fill in `SECRET_KEY` and optional `GITHUB_CLIENT_ID` / `GITHUB_CLIENT_SECRET`:
   ```bash
   cp .env.example .env
   ```
2. Start PostgreSQL, FastAPI backend, and Next.js frontend:
   ```bash
   docker compose up --build
   ```
3. Open `http://localhost:3000` (API docs at `http://localhost:8000/docs`).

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
