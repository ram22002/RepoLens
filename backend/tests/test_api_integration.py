import json
from datetime import datetime, timezone
import httpx

from app.database import SessionLocal
from app.github_client import GitHubClient
from app.models import User
from app.routers import repos as repos_router
from app.security import SESSION_COOKIE_NAME, create_session_token, encrypt_token


def _mock_github_handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    headers = {"x-ratelimit-limit": "60", "x-ratelimit-remaining": "58"}
    now_iso = datetime.now(timezone.utc).isoformat()

    if path == "/search/repositories":
        return httpx.Response(
            200,
            headers=headers,
            json={
                "total_count": 1,
                "items": [
                    {
                        "id": 101,
                        "full_name": "vercel/next.js",
                        "owner": {"login": "vercel"},
                        "name": "next.js",
                        "description": "The React Framework",
                        "language": "JavaScript",
                        "stargazers_count": 125000,
                        "forks_count": 26000,
                        "open_issues_count": 1500,
                        "watchers_count": 125000,
                        "topics": ["react", "nextjs"],
                        "license": {"spdx_id": "MIT"},
                        "updated_at": now_iso,
                        "pushed_at": now_iso,
                        "html_url": "https://github.com/vercel/next.js",
                        "archived": False,
                    }
                ],
            },
        )
    if path.startswith("/repos/") and path.endswith("/languages"):
        return httpx.Response(200, headers=headers, json={"TypeScript": 8000, "JavaScript": 2000})
    if path.startswith("/repos/") and path.endswith("/stats/commit_activity"):
        return httpx.Response(200, headers=headers, json=[{"week": int(datetime.now(timezone.utc).timestamp()), "total": 25}])
    if path.startswith("/repos/") and path.endswith("/commits"):
        return httpx.Response(200, headers=headers, json=[])
    if path.startswith("/repos/") and path.endswith("/contributors"):
        return httpx.Response(
            200,
            headers=headers,
            json=[
                {"login": "dev1", "contributions": 50, "html_url": "https://github.com/dev1"},
                {"login": "dev2", "contributions": 50, "html_url": "https://github.com/dev2"},
            ],
        )
    if path.startswith("/repos/") and path.endswith("/issues"):
        return httpx.Response(200, headers=headers, json=[])
    if path.startswith("/repos/") and path.endswith("/pulls"):
        return httpx.Response(200, headers=headers, json=[])
    if path.startswith("/repos/") and path.endswith("/releases"):
        return httpx.Response(
            200,
            headers=headers,
            json=[{"tag_name": "v1.0.0", "name": "v1.0.0", "published_at": now_iso, "prerelease": False, "html_url": "https://github.com/vercel/next.js/releases/tag/v1.0.0"}],
        )
    if path.startswith("/repos/") and path.endswith("/readme"):
        return httpx.Response(200, headers=headers, text="# Sample\n## Installation\nnpm i\n## Usage\nrun")
    if path.startswith("/repos/") and path.endswith("/contents/.github"):
        return httpx.Response(200, headers=headers, json=[{"name": "workflows"}])
    if path.startswith("/repos/") and path.endswith("/contents"):
        return httpx.Response(200, headers=headers, json=[{"name": "README.md"}, {"name": "LICENSE"}])
    if path.startswith("/repos/"):
        parts = path.strip("/").split("/")
        owner, name = parts[1], parts[2]
        return httpx.Response(
            200,
            headers=headers,
            json={
                "full_name": f"{owner}/{name}",
                "owner": {"login": owner, "avatar_url": "https://avatars.githubusercontent.com/u/1"},
                "name": name,
                "description": "Sample repo",
                "html_url": f"https://github.com/{owner}/{name}",
                "default_branch": "main",
                "language": "TypeScript",
                "topics": ["analytics"],
                "license": {"spdx_id": "MIT"},
                "stargazers_count": 500,
                "forks_count": 50,
                "subscribers_count": 20,
                "open_issues_count": 4,
                "size": 1024,
                "fork": False,
                "archived": False,
                "created_at": now_iso,
                "updated_at": now_iso,
                "pushed_at": now_iso,
            },
        )
    return httpx.Response(404, json={"message": "Not found"})


def test_health_and_auth_me(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("x-frame-options") == "DENY"

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["authenticated"] is False


def test_rate_limit_error_handling(client, monkeypatch):
    def _rate_limited(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            429,
            headers={"x-ratelimit-limit": "60", "x-ratelimit-remaining": "0", "x-ratelimit-reset": "1893456000"},
            json={"message": "API rate limit exceeded"},
        )

    monkeypatch.setattr(
        repos_router,
        "_github_client_for_user",
        lambda _user: GitHubClient(transport=httpx.MockTransport(_rate_limited)),
    )
    res = client.get("/api/repos/search?q=fastapi")
    assert res.status_code == 429
    assert "rate limit" in res.json()["detail"].lower()


def test_search_analytics_compare_and_export(client, monkeypatch):
    monkeypatch.setattr(
        repos_router,
        "_github_client_for_user",
        lambda _user: GitHubClient(transport=httpx.MockTransport(_mock_github_handler)),
    )

    search = client.get("/api/repos/search?q=nextjs")
    assert search.status_code == 200
    assert search.json()["items"][0]["full_name"] == "vercel/next.js"

    analytics = client.get("/api/repos/vercel/next.js/analytics")
    assert analytics.status_code == 200
    data = analytics.json()
    assert data["overview"]["full_name"] == "vercel/next.js"
    assert data["health"]["total_score"] > 0

    csv_resp = client.get("/api/repos/vercel/next.js/export?format=csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]

    pdf_resp = client.get("/api/repos/vercel/next.js/export?format=pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF-1.4")

    cmp_resp = client.post("/api/repos/compare", json={"repositories": ["vercel/next.js", "fastapi/fastapi"]})
    assert cmp_resp.status_code == 200
    assert len(cmp_resp.json()["entries"]) == 2


def test_saved_repos_and_preferences_require_auth_and_crud(client):
    assert client.get("/api/saved").status_code == 401
    assert client.get("/api/preferences").status_code == 401

    with SessionLocal() as db:
        user = User(
            github_id=9991,
            login="tester",
            name="Test User",
            encrypted_access_token=encrypt_token("gho_test"),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        uid = user.id

    cookie = create_session_token(uid)
    client.cookies.set(SESSION_COOKIE_NAME, cookie)

    created = client.post(
        "/api/saved",
        json={"owner": "vercel", "repo_name": "next.js", "language": "TypeScript", "stars": 125000, "health_score": 88},
    )
    assert created.status_code == 201
    saved_id = created.json()["id"]

    listed = client.get("/api/saved")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    patched = client.patch(f"/api/saved/{saved_id}", json={"notes": "Core framework"})
    assert patched.status_code == 200
    assert patched.json()["notes"] == "Core framework"

    deleted = client.delete(f"/api/saved/{saved_id}")
    assert deleted.status_code == 204
    assert client.get("/api/saved").json() == []

    prefs = client.patch("/api/preferences", json={"theme": "dark", "default_timeframe_days": 30})
    assert prefs.status_code == 200
    assert prefs.json()["theme"] == "dark"
    assert prefs.json()["default_timeframe_days"] == 30
