from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.github_client import GitHubAPIError
from app.routers import auth, preferences, repos, saved

settings = get_settings()

app = FastAPI(
    title="RepoLens API",
    version="1.0.0",
    description="GitHub Repository Analytics & Health Scoring Platform API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    return response


@app.exception_handler(GitHubAPIError)
async def github_error_handler(_request: Request, exc: GitHubAPIError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.message,
            "rate_limit": exc.rate_limit.model_dump(mode="json") if exc.rate_limit else None,
        },
    )


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "repolens-api"}


app.include_router(auth.router)
app.include_router(repos.router)
app.include_router(saved.router)
app.include_router(preferences.router)
