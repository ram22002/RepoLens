import asyncio
import hashlib
import json
import time
from datetime import datetime, timezone
from typing import Any
import httpx

from app.config import get_settings
from app.schemas import RateLimitInfo

# ponytail: bounded in-process TTL cache; swap for Redis if horizontally scaled
_CACHE: dict[str, tuple[float, Any, RateLimitInfo]] = {}
_CACHE_TTL_SECONDS = 120.0
_CACHE_MAX_ENTRIES = 256


class GitHubAPIError(Exception):
    def __init__(self, message: str, status_code: int = 502, rate_limit: RateLimitInfo | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.rate_limit = rate_limit


class GitHubNotFoundError(GitHubAPIError):
    def __init__(self, message: str = "Repository or resource not found"):
        super().__init__(message, status_code=404)


class GitHubRateLimitError(GitHubAPIError):
    def __init__(self, message: str, rate_limit: RateLimitInfo | None = None):
        super().__init__(message, status_code=429, rate_limit=rate_limit)


def parse_rate_limit(headers: httpx.Headers) -> RateLimitInfo:
    def _to_int(val: str | None) -> int | None:
        if val is None:
            return None
        try:
            return int(val)
        except ValueError:
            return None

    reset_ts = _to_int(headers.get("x-ratelimit-reset"))
    reset_at = datetime.fromtimestamp(reset_ts, tz=timezone.utc) if reset_ts else None
    return RateLimitInfo(
        limit=_to_int(headers.get("x-ratelimit-limit")),
        remaining=_to_int(headers.get("x-ratelimit-remaining")),
        reset_at=reset_at,
    )


class GitHubClient:
    BASE_URL = "https://api.github.com"

    def __init__(self, token: str | None = None, transport: httpx.AsyncBaseTransport | None = None):
        settings = get_settings()
        self.token = token or settings.github_public_token or None
        self.transport = transport
        self.last_rate_limit = RateLimitInfo()

    def _headers(self, accept: str = "application/vnd.github+json") -> dict[str, str]:
        headers = {
            "Accept": accept,
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "RepoLens/1.0",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.BASE_URL,
            timeout=httpx.Timeout(15.0, connect=5.0),
            transport=self.transport,
            follow_redirects=True,
        )

    async def get_json(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        retry_on_202: bool = False,
        accept: str = "application/vnd.github+json",
    ) -> Any:
        cache_key = None
        if self.transport is None:
            tok_hash = hashlib.sha256((self.token or "anon").encode("utf-8")).hexdigest()[:12]
            cache_key = f"{tok_hash}:{path}:{json.dumps(params or {}, sort_keys=True)}"
            cached = _CACHE.get(cache_key)
            if cached and cached[0] > time.monotonic():
                self.last_rate_limit = cached[2]
                return cached[1]

        async with self._client() as client:
            attempts = 3 if retry_on_202 else 1
            for attempt in range(attempts):
                resp = await client.get(path, params=params, headers=self._headers(accept=accept))
                self.last_rate_limit = parse_rate_limit(resp.headers)

                if resp.status_code == 202 and retry_on_202 and attempt < attempts - 1:
                    await asyncio.sleep(0.8)
                    continue

                if resp.status_code == 202:
                    return None

                if resp.status_code == 404:
                    raise GitHubNotFoundError(f"GitHub resource not found: {path}")

                if resp.status_code in (403, 429):
                    remaining = self.last_rate_limit.remaining
                    if remaining == 0 or resp.status_code == 429 or "rate limit" in resp.text.lower():
                        reset_str = (
                            self.last_rate_limit.reset_at.isoformat()
                            if self.last_rate_limit.reset_at
                            else "soon"
                        )
                        raise GitHubRateLimitError(
                            f"GitHub API rate limit exceeded. Resets at {reset_str}. "
                            "Sign in with GitHub OAuth for a 5,000 req/hr quota.",
                            rate_limit=self.last_rate_limit,
                        )
                    raise GitHubAPIError(
                        f"GitHub API access forbidden ({resp.status_code})",
                        status_code=403,
                        rate_limit=self.last_rate_limit,
                    )

                if resp.status_code >= 400:
                    raise GitHubAPIError(
                        f"GitHub API error {resp.status_code}: {resp.text[:200]}",
                        status_code=resp.status_code,
                        rate_limit=self.last_rate_limit,
                    )

                if resp.status_code == 204 or not resp.content:
                    return None

                payload = resp.json()
                if cache_key is not None:
                    if len(_CACHE) >= _CACHE_MAX_ENTRIES:
                        _CACHE.clear()
                    _CACHE[cache_key] = (time.monotonic() + _CACHE_TTL_SECONDS, payload, self.last_rate_limit)
                return payload

        return None

    async def get_text(self, path: str, accept: str = "application/vnd.github.raw+json") -> str | None:
        async with self._client() as client:
            resp = await client.get(path, headers=self._headers(accept=accept))
            self.last_rate_limit = parse_rate_limit(resp.headers)
            if resp.status_code == 404:
                return None
            if resp.status_code in (403, 429) and self.last_rate_limit.remaining == 0:
                raise GitHubRateLimitError("GitHub API rate limit exceeded", rate_limit=self.last_rate_limit)
            if resp.status_code >= 400:
                return None
            return resp.text

    async def graphql(self, query: str, variables: dict[str, Any]) -> dict[str, Any] | None:
        if not self.token:
            return None
        async with self._client() as client:
            resp = await client.post(
                "/graphql",
                json={"query": query, "variables": variables},
                headers=self._headers(),
            )
            self.last_rate_limit = parse_rate_limit(resp.headers)
            if resp.status_code >= 400:
                return None
            payload = resp.json()
            if "errors" in payload:
                return None
            return payload.get("data")
