# RepoLens API Reference

Interactive OpenAPI documentation is served at `/docs` when running the backend.

## Health
- `GET /api/health` — Returns `{"status": "ok", "service": "repolens-api"}`.

## Authentication
- `GET /api/auth/me` — Returns `{ authenticated, oauth_configured, user }`.
- `GET /api/auth/github/login` — Redirects to GitHub OAuth authorize URL with signed `state`.
- `GET /api/auth/github/callback` — Exchanges OAuth `code`, encrypts token, sets `repolens_session` `HttpOnly` cookie, and redirects to `FRONTEND_URL`.
- `POST /api/auth/logout` — Clears session cookie.

## Repositories
- `GET /api/repos/search?q=&sort=stars&order=desc&page=1&per_page=12` — Searches GitHub repositories and returns paginated items + `rate_limit`.
- `GET /api/repos/{owner}/{repo}/analytics` — Returns full analytics payload: `overview`, `languages`, `commits`, `contributors`, `issues`, `pull_requests`, `documentation`, `health`, `rate_limit`, `data_source`.
- `GET /api/repos/{owner}/{repo}/export?format=csv|pdf` — Downloads CSV or PDF analytics report.
- `POST /api/repos/compare` — Body: `{"repositories": ["owner/a", "owner/b"]}` (2–3 repos). Returns `entries` and `rate_limit`.

## Saved Repositories (Authenticated)
- `GET /api/saved` — Lists user's saved repositories.
- `POST /api/saved` — Bookmarks or updates a repository.
- `DELETE /api/saved/{saved_id}` — Deletes a saved repository owned by the current user.

## Preferences (Authenticated)
- `GET /api/preferences` — Returns `{ theme, default_timeframe_days, compact_mode }`.
- `PATCH /api/preferences` — Updates user preferences.
