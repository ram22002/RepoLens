# RepoLens Security Architecture

## Authentication & Token Storage
- **GitHub OAuth 2.0 CSRF Protection**: Every `/api/auth/github/login` request issues a time-limited (10-minute) HMAC-SHA256 signed `state` token verified on callback.
- **Encrypted Tokens at Rest**: GitHub OAuth access tokens are encrypted using **PyNaCl `SecretBox`** (XSalsa20-Poly1305) before persistence in `users.encrypted_access_token`. Tokens are never returned in API responses or exposed to browser JavaScript.
- **Session Cookies**: Sessions use HMAC-SHA256 signed `HttpOnly`, `SameSite=Lax` cookies (`Secure` in `ENVIRONMENT=production`).

## Input Validation & Injection Prevention
- All API request payloads and query parameters are validated with **Pydantic v2** schemas.
- Repository `owner` and `repo` path segments are strictly validated against `^[A-Za-z0-9_.-]+$` to prevent path traversal or SSRF against GitHub API paths.
- Database queries use **SQLAlchemy 2.0** parameterized statements exclusively.
- No dynamic `eval`, `exec`, or shell execution is used anywhere in the application.

## Secrets Management
- Secrets (`SECRET_KEY`, `TOKEN_ENCRYPTION_KEY`, `GITHUB_CLIENT_SECRET`, `DATABASE_URL`) are loaded from environment variables only.
- `.env` is excluded via `.gitignore`.
