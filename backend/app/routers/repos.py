import asyncio
import re
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.github_client import GitHubClient
from app.models import User
from app.routers.auth import get_optional_user, get_user_github_token
from app.schemas import CompareRequest, CompareResponse, FullRepoAnalytics, RepoSearchResponse
from app.services.analytics import fetch_full_analytics, search_repositories, to_comparison_entry
from app.services.export import export_analytics_csv, export_analytics_pdf

router = APIRouter(prefix="/api/repos", tags=["repositories"])

_SEGMENT_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


def _validate_repo_ref(owner: str, repo: str) -> tuple[str, str]:
    if not _SEGMENT_RE.match(owner) or not _SEGMENT_RE.match(repo):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid repository owner or name")
    return owner, repo


def _github_client_for_user(user: User | None) -> GitHubClient:
    return GitHubClient(token=get_user_github_token(user))


@router.get("/search", response_model=RepoSearchResponse)
async def search_repos(
    q: str = Query(min_length=1, max_length=256),
    sort: Literal["stars", "forks", "updated", "help-wanted-issues"] = "stars",
    order: Literal["desc", "asc"] = "desc",
    page: int = Query(default=1, ge=1, le=50),
    per_page: int = Query(default=12, ge=1, le=30),
    user: User | None = Depends(get_optional_user),
) -> RepoSearchResponse:
    client = _github_client_for_user(user)
    return await search_repositories(client, q=q.strip(), sort=sort, order=order, page=page, per_page=per_page)


@router.get("/{owner}/{repo}/analytics", response_model=FullRepoAnalytics)
async def repo_analytics(
    owner: str,
    repo: str,
    user: User | None = Depends(get_optional_user),
) -> FullRepoAnalytics:
    owner, repo = _validate_repo_ref(owner, repo)
    client = _github_client_for_user(user)
    return await fetch_full_analytics(client, owner, repo)


@router.get("/{owner}/{repo}/export")
async def export_repo_analytics(
    owner: str,
    repo: str,
    format: Literal["csv", "pdf"] = "csv",
    user: User | None = Depends(get_optional_user),
) -> Response:
    owner, repo = _validate_repo_ref(owner, repo)
    client = _github_client_for_user(user)
    analytics = await fetch_full_analytics(client, owner, repo)
    safe_name = f"{owner}-{repo}".replace("/", "_")

    if format == "pdf":
        data = export_analytics_pdf(analytics)
        return Response(
            content=data,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{safe_name}-repolens.pdf"'},
        )

    data = export_analytics_csv(analytics)
    return Response(
        content=data,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}-repolens.csv"'},
    )


@router.post("/compare", response_model=CompareResponse)
async def compare_repos(
    body: CompareRequest,
    user: User | None = Depends(get_optional_user),
) -> CompareResponse:
    parsed: list[tuple[str, str]] = []
    seen: set[str] = set()
    for raw in body.repositories:
        cleaned = raw.strip().strip("/")
        if "/" not in cleaned:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Repository must be in 'owner/name' format: {raw}",
            )
        owner, repo = cleaned.split("/", 1)
        _validate_repo_ref(owner, repo)
        key = f"{owner.lower()}/{repo.lower()}"
        if key not in seen:
            seen.add(key)
            parsed.append((owner, repo))

    if len(parsed) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least 2 distinct repositories to compare.",
        )

    client = _github_client_for_user(user)
    results = await asyncio.gather(*(fetch_full_analytics(client, o, r) for o, r in parsed))
    entries = [to_comparison_entry(res) for res in results]
    return CompareResponse(entries=entries, rate_limit=client.last_rate_limit)
