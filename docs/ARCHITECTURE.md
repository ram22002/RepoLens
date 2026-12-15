# RepoLens Architecture

## System Overview

```
+-----------------------+       HTTPS / Cookies       +------------------------+
|   Next.js Frontend    | <-------------------------> |    FastAPI Backend     |
|  TypeScript + React   |                             |  SQLAlchemy + Alembic  |
|  Tailwind + Recharts  |                             |   PyNaCl + httpx       |
+-----------------------+                             +-----------+------------+
                                                                  |
                                        +-------------------------+-------------------------+
                                        |                                                   |
                                        v                                                   v
                          +---------------------------+                       +---------------------------+
                          |     PostgreSQL 16 DB      |                       |  GitHub REST & GraphQL    |
                          | users, saved_repositories,|                       |  api.github.com           |
                          | user_preferences          |                       +---------------------------+
                          +---------------------------+
```

## Backend (`backend/app/`)

- `config.py`: Environment-driven configuration via `pydantic-settings`.
- `database.py` & `models.py`: SQLAlchemy 2.0 ORM with `User`, `SavedRepository`, and `UserPreference` tables, foreign keys (`ON DELETE CASCADE`), and unique constraints.
- `security.py`: PyNaCl `SecretBox` symmetric authenticated encryption for GitHub OAuth tokens at rest, plus HMAC-SHA256 signed `HttpOnly` session cookies and OAuth CSRF `state` tokens.
- `github_client.py`: Async `httpx` client with rate-limit header parsing (`X-RateLimit-Remaining`, `X-RateLimit-Reset`), 404/403/429 error mapping, and 202 retry handling for GitHub statistics endpoints.
- `services/analytics.py`: Parallel data aggregation (`asyncio.gather`) and deterministic computation of commit velocity, bus factor, issue/PR medians, documentation checks, and 0–100 health scoring.
- `services/export.py`: Server-side CSV and pure-Python PDF 1.4 report generation.

## Frontend (`frontend/src/`)

- Next.js App Router (`app/page.tsx`, `app/repo/[owner]/[name]/page.tsx`, `app/compare/page.tsx`, `app/saved/page.tsx`, `app/settings/page.tsx`).
- `components/AppShell.tsx`: Responsive sidebar navigation, mobile drawer with `Escape` key handling, quick search bar, and theme toggle.
- `components/ThemeProvider.tsx` & `components/AuthProvider.tsx`: Client state for dark/light/system themes and `/api/auth/me` session status.
