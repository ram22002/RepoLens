export interface RateLimitInfo {
  limit: number | null;
  remaining: number | null;
  reset_at: string | null;
}

export interface UserPublic {
  id: number;
  github_id: number;
  login: string;
  name: string | null;
  email: string | null;
  avatar_url: string | null;
}

export interface AuthStatusResponse {
  authenticated: boolean;
  oauth_configured: boolean;
  user: UserPublic | null;
}

export interface UserPreference {
  theme: "system" | "light" | "dark";
  default_timeframe_days: number;
  compact_mode: boolean;
}

export interface SavedRepository {
  id: number;
  owner: string;
  repo_name: string;
  full_name: string;
  description: string | null;
  language: string | null;
  stars: number;
  health_score: number | null;
  notes: string | null;
  created_at: string;
}

export interface RepoSearchItem {
  id: number;
  full_name: string;
  owner: string;
  name: string;
  description: string | null;
  language: string | null;
  stars: number;
  forks: number;
  open_issues: number;
  watchers: number;
  topics: string[];
  license_name: string | null;
  updated_at: string;
  pushed_at: string | null;
  html_url: string;
  archived: boolean;
}

export interface RepoSearchResponse {
  total_count: number;
  page: number;
  per_page: number;
  items: RepoSearchItem[];
  rate_limit: RateLimitInfo;
}

export interface RepoOverview {
  full_name: string;
  owner: string;
  name: string;
  owner_avatar_url: string | null;
  description: string | null;
  homepage: string | null;
  html_url: string;
  default_branch: string;
  language: string | null;
  topics: string[];
  license_name: string | null;
  stars: number;
  forks: number;
  watchers: number;
  open_issues_count: number;
  size_kb: number;
  is_fork: boolean;
  archived: boolean;
  created_at: string;
  updated_at: string;
  pushed_at: string | null;
}

export interface WeeklyCommitPoint {
  week_start: string;
  commits: number;
}

export interface RecentCommitItem {
  sha: string;
  short_sha: string;
  message: string;
  author_name: string;
  author_login: string | null;
  author_avatar: string | null;
  date: string;
  html_url: string;
}

export interface CommitAnalytics {
  total_commits_sampled: number;
  commits_last_4_weeks: number;
  commits_last_12_weeks: number;
  weekly_activity: WeeklyCommitPoint[];
  recent_commits: RecentCommitItem[];
  stats_pending: boolean;
}

export interface ContributorItem {
  login: string;
  avatar_url: string | null;
  html_url: string;
  contributions: number;
  share_percent: number;
}

export interface ContributorAnalytics {
  total_contributors_sampled: number;
  top_contributor_share_percent: number;
  bus_factor_50_percent: number;
  contributors: ContributorItem[];
}

export interface LanguageItem {
  name: string;
  bytes: number;
  percentage: number;
}

export interface IssueItem {
  number: number;
  title: string;
  state: string;
  author: string | null;
  labels: string[];
  comments: number;
  created_at: string;
  closed_at: string | null;
  html_url: string;
}

export interface IssueAnalytics {
  open_count: number;
  closed_sampled_count: number;
  median_close_hours: number | null;
  top_labels: { name: string; count: number }[];
  recent_issues: IssueItem[];
}

export interface PullRequestItem {
  number: number;
  title: string;
  state: string;
  merged: boolean;
  draft: boolean;
  author: string | null;
  created_at: string;
  closed_at: string | null;
  merged_at: string | null;
  html_url: string;
}

export interface PullRequestAnalytics {
  open_count: number;
  closed_sampled_count: number;
  merged_sampled_count: number;
  merge_rate_percent: number;
  median_merge_hours: number | null;
  recent_prs: PullRequestItem[];
}

export interface DocCheckItem {
  key: string;
  label: string;
  present: boolean;
  details: string;
}

export interface DocumentationReport {
  has_readme: boolean;
  readme_length_chars: number;
  readme_headings: string[];
  has_install_section: boolean;
  has_usage_section: boolean;
  has_license: boolean;
  checks: DocCheckItem[];
  score: number;
}

export interface HealthCriterion {
  category: string;
  name: string;
  score: number;
  max_score: number;
  status: "good" | "warning" | "poor";
  detail: string;
}

export interface HealthScoreReport {
  total_score: number;
  grade: "A" | "B" | "C" | "D" | "F";
  criteria: HealthCriterion[];
  recommendations: string[];
}

export interface ReleaseItem {
  tag_name: string;
  name: string;
  published_at: string;
  prerelease: boolean;
  html_url: string;
}

export interface ReleaseAnalytics {
  total_releases_sampled: number;
  latest_tag: string | null;
  latest_published_at: string | null;
  days_since_last_release: number | null;
  recent_releases: ReleaseItem[];
}

export interface RepoInsight {
  id: string;
  severity: "positive" | "advisory" | "risk";
  category: string;
  title: string;
  summary: string;
}

export interface FullRepoAnalytics {
  overview: RepoOverview;
  languages: LanguageItem[];
  commits: CommitAnalytics;
  contributors: ContributorAnalytics;
  issues: IssueAnalytics;
  pull_requests: PullRequestAnalytics;
  releases: ReleaseAnalytics;
  insights: RepoInsight[];
  documentation: DocumentationReport;
  health: HealthScoreReport;
  rate_limit: RateLimitInfo;
  data_source: "authenticated" | "public";
}

export interface RepoComparisonEntry {
  full_name: string;
  stars: number;
  forks: number;
  open_issues_count: number;
  language: string | null;
  health_score: number;
  grade: string;
  commits_last_12_weeks: number;
  contributors_sampled: number;
  bus_factor_50_percent: number;
  pr_merge_rate_percent: number;
  median_pr_merge_hours: number | null;
  median_issue_close_hours: number | null;
  documentation_score: number;
  top_languages: LanguageItem[];
}

export interface CompareResponse {
  entries: RepoComparisonEntry[];
  rate_limit: RateLimitInfo;
}
