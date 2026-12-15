from datetime import datetime, timedelta, timezone

from app.schemas import FullRepoAnalytics, RateLimitInfo, RepoOverview
from app.services.analytics import (
    build_commit_analytics,
    build_contributor_analytics,
    build_documentation_report,
    build_engineering_insights,
    build_issue_analytics,
    build_languages,
    build_pr_analytics,
    build_release_analytics,
    compute_health_score,
)
from app.services.export import export_analytics_csv, export_analytics_pdf


def test_build_languages():
    langs = build_languages({"TypeScript": 7500, "Python": 2500})
    assert len(langs) == 2
    assert langs[0].name == "TypeScript"
    assert langs[0].percentage == 75.0
    assert langs[1].percentage == 25.0


def test_build_contributor_bus_factor():
    raw = [
        {"login": "alice", "contributions": 60, "html_url": "https://github.com/alice"},
        {"login": "bob", "contributions": 30, "html_url": "https://github.com/bob"},
        {"login": "dependabot[bot]", "type": "Bot", "contributions": 50, "html_url": ""},
        {"login": "carol", "contributions": 10, "html_url": "https://github.com/carol"},
    ]
    res = build_contributor_analytics(raw)
    assert res.total_contributors_sampled == 3
    assert res.top_contributor_share_percent == 60.0
    assert res.bus_factor_50_percent == 1


def test_build_issues_and_prs():
    now = datetime.now(timezone.utc)
    c1 = (now - timedelta(hours=10)).isoformat()
    c2 = now.isoformat()
    issues = build_issue_analytics(
        [
            {"number": 1, "title": "Bug", "state": "closed", "created_at": c1, "closed_at": c2, "labels": [{"name": "bug"}], "comments": 2, "html_url": "u"},
            {"number": 2, "title": "PR item", "state": "open", "pull_request": {}, "created_at": c1, "labels": [], "comments": 0, "html_url": "u"},
        ],
        open_issues_total=3,
    )
    assert issues.closed_sampled_count == 1
    assert issues.median_close_hours == 10.0
    assert issues.top_labels[0].name == "bug"

    prs = build_pr_analytics(
        [
            {"number": 10, "title": "Feat", "state": "closed", "created_at": c1, "merged_at": c2, "closed_at": c2, "html_url": "u"},
            {"number": 11, "title": "Closed unmerged", "state": "closed", "created_at": c1, "merged_at": None, "closed_at": c2, "html_url": "u"},
        ]
    )
    assert prs.merged_sampled_count == 1
    assert prs.merge_rate_percent == 50.0
    assert prs.median_merge_hours == 10.0


def test_health_score_and_exports():
    now_iso = datetime.now(timezone.utc).isoformat()
    overview = RepoOverview(
        full_name="acme/repolens",
        owner="acme",
        name="repolens",
        html_url="https://github.com/acme/repolens",
        default_branch="main",
        language="TypeScript",
        license_name="MIT",
        stars=1200,
        forks=140,
        watchers=50,
        open_issues_count=12,
        size_kb=2048,
        is_fork=False,
        archived=False,
        created_at=now_iso,
        updated_at=now_iso,
        pushed_at=now_iso,
    )
    commits = build_commit_analytics([{"week": int(datetime.now(timezone.utc).timestamp()), "total": 30}], [])
    contribs = build_contributor_analytics(
        [
            {"login": "a", "contributions": 25, "html_url": "u"},
            {"login": "b", "contributions": 25, "html_url": "u"},
            {"login": "c", "contributions": 25, "html_url": "u"},
            {"login": "d", "contributions": 25, "html_url": "u"},
        ]
    )
    issues = build_issue_analytics([], 5)
    prs = build_pr_analytics([])
    docs = build_documentation_report(
        "# RepoLens\n## Installation\nRun npm install\n## Usage\nRun start",
        [{"name": "README.md"}, {"name": "LICENSE"}, {"name": "CONTRIBUTING.md"}, {"name": "SECURITY.md"}],
        [{"name": "workflows"}, {"name": "ISSUE_TEMPLATE"}],
        "MIT",
    )
    assert docs.score >= 90
    health = compute_health_score(overview, commits, contribs, issues, prs, docs)
    assert health.total_score >= 75
    assert health.grade in ("A", "B")

    full = FullRepoAnalytics(
        overview=overview,
        languages=build_languages({"TypeScript": 1000}),
        commits=commits,
        contributors=contribs,
        issues=issues,
        pull_requests=prs,
        documentation=docs,
        health=health,
        rate_limit=RateLimitInfo(limit=5000, remaining=4999),
        data_source="public",
    )
    csv_bytes = export_analytics_csv(full)
    assert b"acme/repolens" in csv_bytes
    assert b"Health Criterion" in csv_bytes

    pdf_bytes = export_analytics_pdf(full)
    assert pdf_bytes.startswith(b"%PDF-1.4")
    assert b"%%EOF" in pdf_bytes


def test_releases_and_engineering_insights():
    now_iso = datetime.now(timezone.utc).isoformat()
    overview = RepoOverview(
        full_name="acme/repolens",
        owner="acme",
        name="repolens",
        html_url="https://github.com/acme/repolens",
        default_branch="main",
        language="Python",
        license_name="MIT",
        stars=100,
        forks=10,
        watchers=5,
        open_issues_count=2,
        size_kb=500,
        is_fork=False,
        archived=False,
        created_at=now_iso,
        updated_at=now_iso,
        pushed_at=now_iso,
    )
    releases = build_release_analytics(
        [{"tag_name": "v2.1.0", "name": "v2.1.0", "published_at": now_iso, "prerelease": False, "html_url": "u"}]
    )
    assert releases.latest_tag == "v2.1.0"
    assert releases.days_since_last_release == 0

    commits = build_commit_analytics([{"week": int(datetime.now(timezone.utc).timestamp()), "total": 12}], [])
    contribs = build_contributor_analytics(
        [{"login": "solo", "contributions": 90, "html_url": "u"}, {"login": "helper", "contributions": 10, "html_url": "u"}]
    )
    issues = build_issue_analytics([], 2)
    prs = build_pr_analytics([])
    docs = build_documentation_report("# Test", [{"name": "README.md"}], [], "MIT")
    insights = build_engineering_insights(overview, commits, contribs, issues, prs, releases, docs)
    ids = {i.id for i in insights}
    assert "bus-factor-risk" in ids
    assert "release-active" in ids
