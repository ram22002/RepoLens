import asyncio
import re
from collections import Counter
from datetime import datetime, timezone
from statistics import median
from typing import Any

from app.github_client import GitHubClient, GitHubNotFoundError
from app.schemas import (
    CommitAnalytics,
    ContributorAnalytics,
    ContributorItem,
    DocCheckItem,
    DocumentationReport,
    FullRepoAnalytics,
    HealthCriterion,
    HealthScoreReport,
    IssueAnalytics,
    IssueItem,
    LabelCount,
    LanguageItem,
    PullRequestAnalytics,
    PullRequestItem,
    RecentCommitItem,
    ReleaseAnalytics,
    ReleaseItem,
    RepoComparisonEntry,
    RepoInsight,
    RepoOverview,
    RepoSearchItem,
    RepoSearchResponse,
    WeeklyCommitPoint,
)


def _parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None


def _hours_between(start: str | None, end: str | None) -> float | None:
    d1 = _parse_iso(start)
    d2 = _parse_iso(end)
    if not d1 or not d2:
        return None
    diff = (d2 - d1).total_seconds() / 3600.0
    return round(max(diff, 0.0), 2)


async def search_repositories(
    client: GitHubClient,
    q: str,
    sort: str = "stars",
    order: str = "desc",
    page: int = 1,
    per_page: int = 12,
) -> RepoSearchResponse:
    data = await client.get_json(
        "/search/repositories",
        params={"q": q, "sort": sort, "order": order, "page": page, "per_page": per_page},
    )
    items: list[RepoSearchItem] = []
    for raw in (data or {}).get("items", []):
        owner_data = raw.get("owner") or {}
        lic = raw.get("license") or {}
        items.append(
            RepoSearchItem(
                id=raw["id"],
                full_name=raw["full_name"],
                owner=owner_data.get("login", ""),
                name=raw["name"],
                description=raw.get("description"),
                language=raw.get("language"),
                stars=raw.get("stargazers_count", 0),
                forks=raw.get("forks_count", 0),
                open_issues=raw.get("open_issues_count", 0),
                watchers=raw.get("watchers_count", 0),
                topics=raw.get("topics") or [],
                license_name=lic.get("spdx_id") or lic.get("name"),
                updated_at=raw.get("updated_at", ""),
                pushed_at=raw.get("pushed_at"),
                html_url=raw.get("html_url", ""),
                archived=bool(raw.get("archived", False)),
            )
        )
    return RepoSearchResponse(
        total_count=min(int((data or {}).get("total_count", 0)), 1000),
        page=page,
        per_page=per_page,
        items=items,
        rate_limit=client.last_rate_limit,
    )


def build_languages(raw_languages: dict[str, int] | None) -> list[LanguageItem]:
    if not raw_languages:
        return []
    total = sum(raw_languages.values())
    if total <= 0:
        return []
    sorted_items = sorted(raw_languages.items(), key=lambda kv: kv[1], reverse=True)
    return [
        LanguageItem(
            name=name,
            bytes=size,
            percentage=round((size / total) * 100.0, 2),
        )
        for name, size in sorted_items
    ]


def build_commit_analytics(
    weekly_raw: list[dict[str, Any]] | None,
    commits_raw: list[dict[str, Any]] | None,
) -> CommitAnalytics:
    stats_pending = weekly_raw is None
    weekly_points: list[WeeklyCommitPoint] = []
    if isinstance(weekly_raw, list):
        for entry in weekly_raw[-26:]:
            ts = entry.get("week")
            dt = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d") if ts else ""
            weekly_points.append(WeeklyCommitPoint(week_start=dt, commits=int(entry.get("total", 0))))

    commits_4w = sum(p.commits for p in weekly_points[-4:]) if weekly_points else 0
    commits_12w = sum(p.commits for p in weekly_points[-12:]) if weekly_points else 0

    recent: list[RecentCommitItem] = []
    for raw in (commits_raw or [])[:15]:
        commit_obj = raw.get("commit") or {}
        author_meta = commit_obj.get("author") or {}
        gh_author = raw.get("author") or {}
        sha = raw.get("sha", "")
        msg = (commit_obj.get("message") or "").splitlines()[0][:140]
        recent.append(
            RecentCommitItem(
                sha=sha,
                short_sha=sha[:7],
                message=msg,
                author_name=author_meta.get("name") or gh_author.get("login") or "Unknown",
                author_login=gh_author.get("login"),
                author_avatar=gh_author.get("avatar_url"),
                date=author_meta.get("date") or "",
                html_url=raw.get("html_url") or "",
            )
        )

    return CommitAnalytics(
        total_commits_sampled=sum(p.commits for p in weekly_points),
        commits_last_4_weeks=commits_4w,
        commits_last_12_weeks=commits_12w,
        weekly_activity=weekly_points,
        recent_commits=recent,
        stats_pending=stats_pending,
    )


def build_contributor_analytics(raw_contributors: list[dict[str, Any]] | None) -> ContributorAnalytics:
    items_raw = [c for c in (raw_contributors or []) if c.get("type") != "Bot"]
    total = sum(int(c.get("contributions", 0)) for c in items_raw)
    contributors: list[ContributorItem] = []
    for c in items_raw[:20]:
        contribs = int(c.get("contributions", 0))
        share = round((contribs / total) * 100.0, 2) if total > 0 else 0.0
        contributors.append(
            ContributorItem(
                login=c.get("login", "unknown"),
                avatar_url=c.get("avatar_url"),
                html_url=c.get("html_url", ""),
                contributions=contribs,
                share_percent=share,
            )
        )

    top_share = contributors[0].share_percent if contributors else 0.0
    bus_factor = 0
    cumulative = 0.0
    for c in contributors:
        bus_factor += 1
        cumulative += c.share_percent
        if cumulative >= 50.0:
            break

    return ContributorAnalytics(
        total_contributors_sampled=len(items_raw),
        top_contributor_share_percent=top_share,
        bus_factor_50_percent=bus_factor,
        contributors=contributors,
    )


def build_issue_analytics(raw_issues: list[dict[str, Any]] | None, open_issues_total: int) -> IssueAnalytics:
    pure_issues = [i for i in (raw_issues or []) if "pull_request" not in i]
    closed_issues = [i for i in pure_issues if i.get("state") == "closed"]
    open_sampled = [i for i in pure_issues if i.get("state") == "open"]

    close_durations = [
        h for i in closed_issues if (h := _hours_between(i.get("created_at"), i.get("closed_at"))) is not None
    ]
    median_close = round(median(close_durations), 2) if close_durations else None

    label_counter: Counter[str] = Counter()
    recent_issues: list[IssueItem] = []
    for i in pure_issues[:15]:
        labels = [lbl.get("name", "") for lbl in (i.get("labels") or []) if lbl.get("name")]
        for lbl in labels:
            label_counter[lbl] += 1
        recent_issues.append(
            IssueItem(
                number=i.get("number", 0),
                title=i.get("title", ""),
                state=i.get("state", "open"),
                author=(i.get("user") or {}).get("login"),
                labels=labels,
                comments=int(i.get("comments", 0)),
                created_at=i.get("created_at", ""),
                closed_at=i.get("closed_at"),
                html_url=i.get("html_url", ""),
            )
        )

    top_labels = [LabelCount(name=k, count=v) for k, v in label_counter.most_common(8)]
    return IssueAnalytics(
        open_count=max(open_issues_total, len(open_sampled)),
        closed_sampled_count=len(closed_issues),
        median_close_hours=median_close,
        top_labels=top_labels,
        recent_issues=recent_issues,
    )


def build_pr_analytics(raw_prs: list[dict[str, Any]] | None) -> PullRequestAnalytics:
    prs = raw_prs or []
    open_prs = [p for p in prs if p.get("state") == "open"]
    closed_prs = [p for p in prs if p.get("state") == "closed"]
    merged_prs = [p for p in closed_prs if p.get("merged_at")]

    merge_rate = round((len(merged_prs) / len(closed_prs)) * 100.0, 2) if closed_prs else 0.0
    merge_durations = [
        h for p in merged_prs if (h := _hours_between(p.get("created_at"), p.get("merged_at"))) is not None
    ]
    median_merge = round(median(merge_durations), 2) if merge_durations else None

    recent_prs: list[PullRequestItem] = []
    for p in prs[:15]:
        recent_prs.append(
            PullRequestItem(
                number=p.get("number", 0),
                title=p.get("title", ""),
                state=p.get("state", "open"),
                merged=bool(p.get("merged_at")),
                draft=bool(p.get("draft", False)),
                author=(p.get("user") or {}).get("login"),
                created_at=p.get("created_at", ""),
                closed_at=p.get("closed_at"),
                merged_at=p.get("merged_at"),
                html_url=p.get("html_url", ""),
            )
        )

    return PullRequestAnalytics(
        open_count=len(open_prs),
        closed_sampled_count=len(closed_prs),
        merged_sampled_count=len(merged_prs),
        merge_rate_percent=merge_rate,
        median_merge_hours=median_merge,
        recent_prs=recent_prs,
    )


def build_documentation_report(
    readme_text: str | None,
    root_contents: list[dict[str, Any]] | None,
    github_dir_contents: list[dict[str, Any]] | None,
    license_name: str | None,
) -> DocumentationReport:
    has_readme = bool(readme_text and readme_text.strip())
    readme_len = len(readme_text or "")
    headings = re.findall(r"^#{1,3}\s+(.+)$", readme_text or "", flags=re.MULTILINE)[:15]
    headings_lower = " ".join(h.lower() for h in headings)

    has_install = any(k in headings_lower for k in ("install", "setup", "getting started", "quickstart"))
    has_usage = any(k in headings_lower for k in ("usage", "example", "api", "documentation", "docs"))

    root_names = {str(item.get("name", "")).lower() for item in (root_contents or [])}
    gh_names = {str(item.get("name", "")).lower() for item in (github_dir_contents or [])}

    has_license = bool(license_name) or any(n.startswith("license") or n.startswith("copying") for n in root_names)
    has_contributing = any("contributing" in n for n in root_names | gh_names)
    has_coc = any("code_of_conduct" in n for n in root_names | gh_names)
    has_security = any("security" in n for n in root_names | gh_names)
    has_ci = "workflows" in gh_names or ".travis.yml" in root_names or ".circleci" in root_names
    has_templates = any("template" in n for n in gh_names)

    checks = [
        DocCheckItem(
            key="readme",
            label="README.md present",
            present=has_readme,
            details=f"{readme_len} characters, {len(headings)} headings" if has_readme else "No README found",
        ),
        DocCheckItem(
            key="install_usage",
            label="Installation & Usage sections",
            present=has_install and has_usage,
            details="Install and usage headings detected"
            if (has_install and has_usage)
            else "Missing clear install or usage section headings",
        ),
        DocCheckItem(
            key="license",
            label="Open-source License",
            present=has_license,
            details=license_name or ("License file present" if has_license else "No license detected"),
        ),
        DocCheckItem(
            key="contributing",
            label="CONTRIBUTING guide",
            present=has_contributing,
            details="Present in repository" if has_contributing else "No CONTRIBUTING.md found",
        ),
        DocCheckItem(
            key="code_of_conduct",
            label="Code of Conduct",
            present=has_coc,
            details="Present in repository" if has_coc else "No CODE_OF_CONDUCT.md found",
        ),
        DocCheckItem(
            key="security",
            label="Security Policy (SECURITY.md)",
            present=has_security,
            details="Present in repository" if has_security else "No SECURITY.md found",
        ),
        DocCheckItem(
            key="ci",
            label="CI/CD Workflows (.github/workflows)",
            present=has_ci,
            details="Automated workflows configured" if has_ci else "No CI workflow directory found",
        ),
        DocCheckItem(
            key="templates",
            label="Issue / PR Templates",
            present=has_templates,
            details="Templates found in .github" if has_templates else "No issue/PR templates found",
        ),
    ]

    weights = {
        "readme": 25,
        "install_usage": 15,
        "license": 20,
        "contributing": 10,
        "code_of_conduct": 5,
        "security": 10,
        "ci": 10,
        "templates": 5,
    }
    score = sum(weights[c.key] for c in checks if c.present)
    return DocumentationReport(
        has_readme=has_readme,
        readme_length_chars=readme_len,
        readme_headings=headings,
        has_install_section=has_install,
        has_usage_section=has_usage,
        has_license=has_license,
        checks=checks,
        score=score,
    )


def compute_health_score(
    overview: RepoOverview,
    commits: CommitAnalytics,
    contributors: ContributorAnalytics,
    issues: IssueAnalytics,
    prs: PullRequestAnalytics,
    docs: DocumentationReport,
) -> HealthScoreReport:
    criteria: list[HealthCriterion] = []
    recommendations: list[str] = []

    # 1. Recent Push / Maintenance Freshness (20 pts)
    pushed_dt = _parse_iso(overview.pushed_at)
    days_since_push = (datetime.now(timezone.utc) - pushed_dt).days if pushed_dt else 999
    if days_since_push <= 14:
        fresh_pts, fresh_status = 20, "good"
    elif days_since_push <= 60:
        fresh_pts, fresh_status = 14, "good"
    elif days_since_push <= 180:
        fresh_pts, fresh_status = 8, "warning"
        recommendations.append("Repository has not been pushed to in over 2 months.")
    else:
        fresh_pts, fresh_status = 2, "poor"
        recommendations.append("Repository appears stale (no pushes in 6+ months).")
    criteria.append(
        HealthCriterion(
            category="Activity",
            name="Maintenance Freshness",
            score=fresh_pts,
            max_score=20,
            status=fresh_status,
            detail=f"Last pushed {days_since_push} day(s) ago",
        )
    )

    # 2. Commit Velocity (15 pts)
    c12 = commits.commits_last_12_weeks
    if c12 >= 24:
        vel_pts, vel_status = 15, "good"
    elif c12 >= 6:
        vel_pts, vel_status = 10, "good"
    elif c12 >= 1:
        vel_pts, vel_status = 5, "warning"
    else:
        vel_pts, vel_status = (8 if commits.stats_pending else 2), "warning"
        if not commits.stats_pending:
            recommendations.append("Very low commit velocity over the last 12 weeks.")
    criteria.append(
        HealthCriterion(
            category="Activity",
            name="12-Week Commit Velocity",
            score=vel_pts,
            max_score=15,
            status=vel_status,
            detail="Stats computing on GitHub" if commits.stats_pending else f"{c12} commits in last 12 weeks",
        )
    )

    # 3. Bus Factor & Contributor Diversity (20 pts)
    bf = contributors.bus_factor_50_percent
    if bf >= 4:
        bf_pts, bf_status = 20, "good"
    elif bf >= 2:
        bf_pts, bf_status = 14, "good"
    elif bf == 1:
        bf_pts, bf_status = 7, "warning"
        recommendations.append("High contributor concentration (bus factor = 1). Encourage broader maintainership.")
    else:
        bf_pts, bf_status = 2, "poor"
    criteria.append(
        HealthCriterion(
            category="Community",
            name="Contributor Bus Factor",
            score=bf_pts,
            max_score=20,
            status=bf_status,
            detail=f"50% of sampled commits come from top {bf} contributor(s)",
        )
    )

    # 4. PR & Issue Responsiveness (20 pts)
    pr_pts = 10 if prs.merge_rate_percent >= 60 else (6 if prs.merge_rate_percent >= 30 else 3)
    issue_pts = 10 if (issues.median_close_hours is not None and issues.median_close_hours <= 168) else 6
    if issues.closed_sampled_count == 0 and issues.open_count > 10:
        issue_pts = 3
        recommendations.append("Issues show low resolution rate in recent sample.")
    resp_pts = pr_pts + issue_pts
    resp_status = "good" if resp_pts >= 15 else ("warning" if resp_pts >= 10 else "poor")
    criteria.append(
        HealthCriterion(
            category="Maintenance",
            name="PR & Issue Responsiveness",
            score=resp_pts,
            max_score=20,
            status=resp_status,
            detail=f"PR merge rate {prs.merge_rate_percent}%, median issue close "
            + (f"{issues.median_close_hours}h" if issues.median_close_hours is not None else "N/A"),
        )
    )

    # 5. Documentation & Governance (25 pts)
    doc_pts = round((docs.score / 100.0) * 25)
    doc_status = "good" if doc_pts >= 18 else ("warning" if doc_pts >= 11 else "poor")
    if not docs.has_license:
        recommendations.append("Add an explicit open-source LICENSE file.")
    if not any(c.key == "security" and c.present for c in docs.checks):
        recommendations.append("Add a SECURITY.md vulnerability disclosure policy.")
    if not any(c.key == "ci" and c.present for c in docs.checks):
        recommendations.append("Configure automated CI workflows in .github/workflows.")
    criteria.append(
        HealthCriterion(
            category="Documentation",
            name="Documentation & Governance",
            score=doc_pts,
            max_score=25,
            status=doc_status,
            detail=f"Documentation completeness {docs.score}/100",
        )
    )

    total = max(0, min(100, sum(c.score for c in criteria)))
    if overview.archived:
        total = min(total, 40)
        recommendations.insert(0, "Repository is archived and read-only.")

    if total >= 85:
        grade = "A"
    elif total >= 70:
        grade = "B"
    elif total >= 55:
        grade = "C"
    elif total >= 40:
        grade = "D"
    else:
        grade = "F"

    return HealthScoreReport(
        total_score=total,
        grade=grade,
        criteria=criteria,
        recommendations=recommendations,
    )


def build_release_analytics(raw_releases: list[dict[str, Any]] | None) -> ReleaseAnalytics:
    items: list[ReleaseItem] = []
    safe_list = raw_releases if isinstance(raw_releases, list) else []
    for r in safe_list[:10]:
        if r.get("draft"):
            continue
        items.append(
            ReleaseItem(
                tag_name=r.get("tag_name") or "",
                name=r.get("name") or r.get("tag_name") or "Release",
                published_at=r.get("published_at") or r.get("created_at") or "",
                prerelease=bool(r.get("prerelease", False)),
                html_url=r.get("html_url") or "",
            )
        )
    latest = items[0] if items else None
    days_since: int | None = None
    if latest and latest.published_at:
        dt = _parse_iso(latest.published_at)
        if dt:
            days_since = max(0, (datetime.now(timezone.utc) - dt).days)
    return ReleaseAnalytics(
        total_releases_sampled=len(items),
        latest_tag=latest.tag_name if latest else None,
        latest_published_at=latest.published_at if latest else None,
        days_since_last_release=days_since,
        recent_releases=items,
    )


def build_engineering_insights(
    overview: RepoOverview,
    commits: CommitAnalytics,
    contributors: ContributorAnalytics,
    issues: IssueAnalytics,
    prs: PullRequestAnalytics,
    releases: ReleaseAnalytics,
    docs: DocumentationReport,
) -> list[RepoInsight]:
    insights: list[RepoInsight] = []

    avg_4w_from_12w = commits.commits_last_12_weeks / 3.0 if commits.commits_last_12_weeks > 0 else 0.0
    if not commits.stats_pending:
        if commits.commits_last_4_weeks > avg_4w_from_12w * 1.15 and commits.commits_last_4_weeks >= 8:
            insights.append(
                RepoInsight(
                    id="velocity-accelerating",
                    severity="positive",
                    category="Velocity",
                    title="Commit velocity is accelerating",
                    summary=f"{commits.commits_last_4_weeks} commits in the last 4 weeks vs {avg_4w_from_12w:.1f}/4w 12-week baseline.",
                )
            )
        elif commits.commits_last_4_weeks == 0 and not overview.archived:
            insights.append(
                RepoInsight(
                    id="velocity-stalled",
                    severity="advisory",
                    category="Velocity",
                    title="No commits recorded in the last 4 weeks",
                    summary="Recent development activity has paused on the default branch.",
                )
            )

    if contributors.bus_factor_50_percent == 1 and contributors.total_contributors_sampled > 1:
        insights.append(
            RepoInsight(
                id="bus-factor-risk",
                severity="risk",
                category="Maintainers",
                title="Single-maintainer concentration risk",
                summary=f"Top contributor accounts for {contributors.top_contributor_share_percent}% of sampled commits (bus factor = 1).",
            )
        )
    elif contributors.bus_factor_50_percent >= 4:
        insights.append(
            RepoInsight(
                id="bus-factor-healthy",
                severity="positive",
                category="Maintainers",
                title="Distributed contributor ownership",
                summary=f"{contributors.bus_factor_50_percent} contributors share the top 50% of commit volume.",
            )
        )

    if prs.median_merge_hours is not None:
        if prs.median_merge_hours <= 48 and prs.merge_rate_percent >= 65:
            insights.append(
                RepoInsight(
                    id="pr-fast",
                    severity="positive",
                    category="Pull Requests",
                    title="Fast PR review & merge cycle",
                    summary=f"{prs.merge_rate_percent}% merge rate with a median turnaround of {prs.median_merge_hours}h.",
                )
            )
        elif prs.median_merge_hours > 168:
            insights.append(
                RepoInsight(
                    id="pr-slow",
                    severity="advisory",
                    category="Pull Requests",
                    title="Long PR merge turnaround",
                    summary=f"Median time to merge is {prs.median_merge_hours}h across recent pull requests.",
                )
            )

    if releases.latest_tag and releases.days_since_last_release is not None:
        if releases.days_since_last_release <= 45:
            insights.append(
                RepoInsight(
                    id="release-active",
                    severity="positive",
                    category="Releases",
                    title=f"Active release cadence ({releases.latest_tag})",
                    summary=f"Latest release published {releases.days_since_last_release} day(s) ago.",
                )
            )
        elif releases.days_since_last_release > 180:
            insights.append(
                RepoInsight(
                    id="release-stale",
                    severity="advisory",
                    category="Releases",
                    title=f"No recent releases since {releases.latest_tag}",
                    summary=f"Last tagged release was {releases.days_since_last_release} days ago.",
                )
            )

    if docs.score < 60:
        insights.append(
            RepoInsight(
                id="docs-gap",
                severity="risk",
                category="Governance",
                title="Documentation & governance gaps",
                summary=f"Documentation completeness scored {docs.score}/100; consider adding missing policy or guide files.",
            )
        )

    return insights


async def fetch_full_analytics(client: GitHubClient, owner: str, repo: str) -> FullRepoAnalytics:
    repo_raw = await client.get_json(f"/repos/{owner}/{repo}")
    if not repo_raw:
        raise GitHubNotFoundError(f"Repository {owner}/{repo} not found")

    (
        languages_raw,
        weekly_raw,
        commits_raw,
        contributors_raw,
        issues_raw,
        prs_raw,
        readme_text,
        root_contents,
        github_contents,
        releases_raw,
    ) = await asyncio.gather(
        client.get_json(f"/repos/{owner}/{repo}/languages"),
        client.get_json(f"/repos/{owner}/{repo}/stats/commit_activity", retry_on_202=True),
        client.get_json(f"/repos/{owner}/{repo}/commits", params={"per_page": 20}),
        client.get_json(f"/repos/{owner}/{repo}/contributors", params={"per_page": 20}),
        client.get_json(f"/repos/{owner}/{repo}/issues", params={"state": "all", "per_page": 40, "sort": "updated"}),
        client.get_json(f"/repos/{owner}/{repo}/pulls", params={"state": "all", "per_page": 40, "sort": "updated"}),
        client.get_text(f"/repos/{owner}/{repo}/readme"),
        client.get_json(f"/repos/{owner}/{repo}/contents"),
        client.get_json(f"/repos/{owner}/{repo}/contents/.github"),
        client.get_json(f"/repos/{owner}/{repo}/releases", params={"per_page": 10}),
        return_exceptions=True,
    )

    def _safe(val: Any, default: Any = None) -> Any:
        return default if isinstance(val, Exception) else val

    lic = repo_raw.get("license") or {}
    owner_obj = repo_raw.get("owner") or {}
    overview = RepoOverview(
        full_name=repo_raw["full_name"],
        owner=owner_obj.get("login", owner),
        name=repo_raw["name"],
        owner_avatar_url=owner_obj.get("avatar_url"),
        description=repo_raw.get("description"),
        homepage=repo_raw.get("homepage") or None,
        html_url=repo_raw.get("html_url", ""),
        default_branch=repo_raw.get("default_branch", "main"),
        language=repo_raw.get("language"),
        topics=repo_raw.get("topics") or [],
        license_name=lic.get("spdx_id") or lic.get("name"),
        stars=int(repo_raw.get("stargazers_count", 0)),
        forks=int(repo_raw.get("forks_count", 0)),
        watchers=int(repo_raw.get("subscribers_count") or repo_raw.get("watchers_count") or 0),
        open_issues_count=int(repo_raw.get("open_issues_count", 0)),
        size_kb=int(repo_raw.get("size", 0)),
        is_fork=bool(repo_raw.get("fork", False)),
        archived=bool(repo_raw.get("archived", False)),
        created_at=repo_raw.get("created_at", ""),
        updated_at=repo_raw.get("updated_at", ""),
        pushed_at=repo_raw.get("pushed_at"),
    )

    languages = build_languages(_safe(languages_raw, {}))
    commits = build_commit_analytics(_safe(weekly_raw), _safe(commits_raw, []))
    contributors = build_contributor_analytics(_safe(contributors_raw, []))
    issues = build_issue_analytics(_safe(issues_raw, []), overview.open_issues_count)
    prs = build_pr_analytics(_safe(prs_raw, []))
    releases = build_release_analytics(_safe(releases_raw, []))
    docs = build_documentation_report(
        _safe(readme_text),
        _safe(root_contents, []),
        _safe(github_contents, []),
        overview.license_name,
    )
    health = compute_health_score(overview, commits, contributors, issues, prs, docs)
    insights = build_engineering_insights(overview, commits, contributors, issues, prs, releases, docs)

    return FullRepoAnalytics(
        overview=overview,
        languages=languages,
        commits=commits,
        contributors=contributors,
        issues=issues,
        pull_requests=prs,
        releases=releases,
        insights=insights,
        documentation=docs,
        health=health,
        rate_limit=client.last_rate_limit,
        data_source="authenticated" if client.token else "public",
    )


def to_comparison_entry(analytics: FullRepoAnalytics) -> RepoComparisonEntry:
    return RepoComparisonEntry(
        full_name=analytics.overview.full_name,
        stars=analytics.overview.stars,
        forks=analytics.overview.forks,
        open_issues_count=analytics.overview.open_issues_count,
        language=analytics.overview.language,
        health_score=analytics.health.total_score,
        grade=analytics.health.grade,
        commits_last_12_weeks=analytics.commits.commits_last_12_weeks,
        contributors_sampled=analytics.contributors.total_contributors_sampled,
        bus_factor_50_percent=analytics.contributors.bus_factor_50_percent,
        pr_merge_rate_percent=analytics.pull_requests.merge_rate_percent,
        median_pr_merge_hours=analytics.pull_requests.median_merge_hours,
        median_issue_close_hours=analytics.issues.median_close_hours,
        documentation_score=analytics.documentation.score,
        top_languages=analytics.languages[:5],
    )
