from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class RateLimitInfo(BaseModel):
    limit: int | None = None
    remaining: int | None = None
    reset_at: datetime | None = None


class UserPublic(BaseModel):
    id: int
    github_id: int
    login: str
    name: str | None = None
    email: str | None = None
    avatar_url: str | None = None


class AuthStatusResponse(BaseModel):
    authenticated: bool
    oauth_configured: bool
    user: UserPublic | None = None


class UserPreferenceOut(BaseModel):
    theme: Literal["system", "light", "dark"] = "system"
    default_timeframe_days: int = 90
    compact_mode: bool = False


class UserPreferenceUpdate(BaseModel):
    theme: Literal["system", "light", "dark"] | None = None
    default_timeframe_days: int | None = Field(default=None, ge=7, le=365)
    compact_mode: bool | None = None


class SavedRepositoryCreate(BaseModel):
    owner: str = Field(min_length=1, max_length=255)
    repo_name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    language: str | None = None
    stars: int = 0
    health_score: int | None = Field(default=None, ge=0, le=100)
    notes: str | None = Field(default=None, max_length=2000)


class SavedRepositoryUpdate(BaseModel):
    notes: str | None = Field(default=None, max_length=2000)


class SavedRepositoryOut(BaseModel):
    id: int
    owner: str
    repo_name: str
    full_name: str
    description: str | None = None
    language: str | None = None
    stars: int
    health_score: int | None = None
    notes: str | None = None
    created_at: datetime


class RepoSearchItem(BaseModel):
    id: int
    full_name: str
    owner: str
    name: str
    description: str | None = None
    language: str | None = None
    stars: int
    forks: int
    open_issues: int
    watchers: int
    topics: list[str] = []
    license_name: str | None = None
    updated_at: str
    pushed_at: str | None = None
    html_url: str
    archived: bool = False


class RepoSearchResponse(BaseModel):
    total_count: int
    page: int
    per_page: int
    items: list[RepoSearchItem]
    rate_limit: RateLimitInfo


class RepoOverview(BaseModel):
    full_name: str
    owner: str
    name: str
    owner_avatar_url: str | None = None
    description: str | None = None
    homepage: str | None = None
    html_url: str
    default_branch: str
    language: str | None = None
    topics: list[str] = []
    license_name: str | None = None
    stars: int
    forks: int
    watchers: int
    open_issues_count: int
    size_kb: int
    is_fork: bool
    archived: bool
    created_at: str
    updated_at: str
    pushed_at: str | None = None


class WeeklyCommitPoint(BaseModel):
    week_start: str
    commits: int


class RecentCommitItem(BaseModel):
    sha: str
    short_sha: str
    message: str
    author_name: str
    author_login: str | None = None
    author_avatar: str | None = None
    date: str
    html_url: str


class CommitAnalytics(BaseModel):
    total_commits_sampled: int
    commits_last_4_weeks: int
    commits_last_12_weeks: int
    weekly_activity: list[WeeklyCommitPoint]
    recent_commits: list[RecentCommitItem]
    stats_pending: bool = False


class ContributorItem(BaseModel):
    login: str
    avatar_url: str | None = None
    html_url: str
    contributions: int
    share_percent: float


class ContributorAnalytics(BaseModel):
    total_contributors_sampled: int
    top_contributor_share_percent: float
    bus_factor_50_percent: int
    contributors: list[ContributorItem]


class LanguageItem(BaseModel):
    name: str
    bytes: int
    percentage: float


class IssueItem(BaseModel):
    number: int
    title: str
    state: str
    author: str | None = None
    labels: list[str] = []
    comments: int
    created_at: str
    closed_at: str | None = None
    html_url: str


class LabelCount(BaseModel):
    name: str
    count: int


class IssueAnalytics(BaseModel):
    open_count: int
    closed_sampled_count: int
    median_close_hours: float | None = None
    top_labels: list[LabelCount]
    recent_issues: list[IssueItem]


class PullRequestItem(BaseModel):
    number: int
    title: str
    state: str
    merged: bool
    draft: bool
    author: str | None = None
    created_at: str
    closed_at: str | None = None
    merged_at: str | None = None
    html_url: str


class PullRequestAnalytics(BaseModel):
    open_count: int
    closed_sampled_count: int
    merged_sampled_count: int
    merge_rate_percent: float
    median_merge_hours: float | None = None
    recent_prs: list[PullRequestItem]


class DocCheckItem(BaseModel):
    key: str
    label: str
    present: bool
    details: str


class DocumentationReport(BaseModel):
    has_readme: bool
    readme_length_chars: int
    readme_headings: list[str]
    has_install_section: bool
    has_usage_section: bool
    has_license: bool
    checks: list[DocCheckItem]
    score: int


class HealthCriterion(BaseModel):
    category: str
    name: str
    score: int
    max_score: int
    status: Literal["good", "warning", "poor"]
    detail: str


class HealthScoreReport(BaseModel):
    total_score: int
    grade: Literal["A", "B", "C", "D", "F"]
    criteria: list[HealthCriterion]
    recommendations: list[str]


class ReleaseItem(BaseModel):
    tag_name: str
    name: str
    published_at: str
    prerelease: bool = False
    html_url: str


class ReleaseAnalytics(BaseModel):
    total_releases_sampled: int
    latest_tag: str | None = None
    latest_published_at: str | None = None
    days_since_last_release: int | None = None
    recent_releases: list[ReleaseItem] = []


class RepoInsight(BaseModel):
    id: str
    severity: Literal["positive", "advisory", "risk"]
    category: str
    title: str
    summary: str


class FullRepoAnalytics(BaseModel):
    overview: RepoOverview
    languages: list[LanguageItem]
    commits: CommitAnalytics
    contributors: ContributorAnalytics
    issues: IssueAnalytics
    pull_requests: PullRequestAnalytics
    releases: ReleaseAnalytics = ReleaseAnalytics(total_releases_sampled=0)
    insights: list[RepoInsight] = []
    documentation: DocumentationReport
    health: HealthScoreReport
    rate_limit: RateLimitInfo
    data_source: Literal["authenticated", "public"]


class CompareRequest(BaseModel):
    repositories: list[str] = Field(min_length=2, max_length=3)


class RepoComparisonEntry(BaseModel):
    full_name: str
    stars: int
    forks: int
    open_issues_count: int
    language: str | None = None
    health_score: int
    grade: str
    commits_last_12_weeks: int
    contributors_sampled: int
    bus_factor_50_percent: int
    pr_merge_rate_percent: float
    median_pr_merge_hours: float | None = None
    median_issue_close_hours: float | None = None
    documentation_score: int
    top_languages: list[LanguageItem]


class CompareResponse(BaseModel):
    entries: list[RepoComparisonEntry]
    rate_limit: RateLimitInfo
