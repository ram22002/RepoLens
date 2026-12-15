"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  AlertCircle,
  Bookmark,
  CheckCircle2,
  Download,
  ExternalLink,
  FileText,
  GitBranch,
  GitCommit,
  GitCompare,
  GitFork,
  GitPullRequest,
  RefreshCw,
  Scale,
  ShieldCheck,
  Sparkles,
  Star,
  Tag,
  Users,
  XCircle,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, getExportUrl } from "@/lib/api";
import type { FullRepoAnalytics } from "@/lib/types";
import { useAuth } from "@/components/AuthProvider";
import { DashboardSkeleton, ErrorState, HealthBadge } from "@/components/States";

type TabId = "overview" | "contributors" | "issues" | "health";

export default function RepoAnalyticsPage() {
  const params = useParams<{ owner: string; name: string }>();
  const owner = decodeURIComponent(params.owner);
  const name = decodeURIComponent(params.name);

  const { authenticated } = useAuth();
  const [data, setData] = useState<FullRepoAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<TabId>("overview");
  const [commitWeeks, setCommitWeeks] = useState<4 | 12 | 26>(26);
  const [saveMessage, setSaveMessage] = useState<string | null>(null);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getRepoAnalytics(owner, name);
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load repository analytics");
    } finally {
      setLoading(false);
    }
  }, [owner, name]);

  useEffect(() => {
    void loadAnalytics();
  }, [loadAnalytics]);

  const handleSave = async () => {
    if (!data) return;
    if (!authenticated) {
      setSaveMessage("Sign in with GitHub in the sidebar to save repositories.");
      return;
    }
    try {
      await api.saveRepo({
        owner: data.overview.owner,
        repo_name: data.overview.name,
        description: data.overview.description,
        language: data.overview.language,
        stars: data.overview.stars,
        health_score: data.health.total_score,
      });
      setSaveMessage("Saved to your repositories.");
    } catch (err) {
      setSaveMessage(err instanceof Error ? err.message : "Unable to save repository.");
    }
  };

  if (loading) return <DashboardSkeleton />;
  if (error || !data) {
    return (
      <ErrorState
        title={`Could not analyze ${owner}/${name}`}
        message={error || "Unexpected empty response"}
        onRetry={() => void loadAnalytics()}
      />
    );
  }

  const { overview, languages, commits, contributors, issues, pull_requests, releases, insights, documentation, health, rate_limit, data_source } = data;
  const visibleWeeklyCommits = commits.weekly_activity.slice(-commitWeeks);

  const tooltipStyle = {
    backgroundColor: "var(--surface)",
    borderColor: "var(--border)",
    borderRadius: "0.75rem",
    color: "var(--text-primary)",
    fontSize: "12px",
  };

  return (
    <div className="space-y-6">
      {/* Header Card */}
      <section className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6">
        <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
          <div className="flex items-start gap-4 min-w-0">
            {overview.owner_avatar_url && (
              <img
                src={overview.owner_avatar_url}
                alt={overview.owner}
                className="h-12 w-12 rounded-xl border border-[var(--border)] shrink-0"
              />
            )}
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2.5">
                <h1 className="text-xl sm:text-2xl font-bold tracking-tight break-all">
                  {overview.full_name}
                </h1>
                <HealthBadge score={health.total_score} grade={health.grade} />
                {overview.archived && (
                  <span className="rounded-full bg-amber-500/10 px-2.5 py-0.5 text-xs font-semibold text-amber-600 dark:text-amber-400">
                    Archived
                  </span>
                )}
              </div>
              <p className="mt-1.5 text-sm text-[var(--text-secondary)]">
                {overview.description || "No description provided."}
              </p>
              <div className="mt-3 flex flex-wrap items-center gap-4 text-xs text-[var(--text-secondary)]">
                <span className="inline-flex items-center gap-1">
                  <Star className="h-3.5 w-3.5" aria-hidden="true" />
                  {overview.stars.toLocaleString()} stars
                </span>
                <span className="inline-flex items-center gap-1">
                  <GitFork className="h-3.5 w-3.5" aria-hidden="true" />
                  {overview.forks.toLocaleString()} forks
                </span>
                <span className="inline-flex items-center gap-1">
                  <GitBranch className="h-3.5 w-3.5" aria-hidden="true" />
                  {overview.default_branch}
                </span>
                <span className="inline-flex items-center gap-1">
                  <Scale className="h-3.5 w-3.5" aria-hidden="true" />
                  {overview.license_name || "No license"}
                </span>
              </div>
              {overview.topics.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {overview.topics.slice(0, 8).map((t) => (
                    <span
                      key={t}
                      className="rounded-md bg-[var(--surface-muted)] px-2 py-0.5 text-[11px] font-medium text-[var(--text-secondary)]"
                    >
                      {t}
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Actions */}
          <div className="flex flex-wrap items-center gap-2 shrink-0">
            <span className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border)] bg-[var(--surface-muted)] px-2.5 py-1.5 text-[11px] font-medium text-[var(--text-secondary)]">
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-500" aria-hidden="true" />
              {data_source === "authenticated" ? "OAuth" : "Public"}
              {rate_limit.remaining !== null ? ` · ${rate_limit.remaining}/${rate_limit.limit}` : ""}
            </span>
            <button
              type="button"
              onClick={() => void loadAnalytics()}
              aria-label="Refresh repository analytics"
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-xs font-semibold hover:bg-[var(--surface-muted)]"
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              Refresh
            </button>
            <button
              type="button"
              onClick={() => void handleSave()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-xs font-semibold hover:bg-[var(--surface-muted)]"
            >
              <Bookmark className="h-3.5 w-3.5" aria-hidden="true" />
              Save
            </button>
            <Link
              href={`/compare?repos=${encodeURIComponent(overview.full_name)}`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-xs font-semibold hover:bg-[var(--surface-muted)]"
            >
              <GitCompare className="h-3.5 w-3.5" aria-hidden="true" />
              Compare
            </Link>
            <a
              href={getExportUrl(overview.owner, overview.name, "csv")}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-xs font-semibold hover:bg-[var(--surface-muted)]"
            >
              <Download className="h-3.5 w-3.5" aria-hidden="true" />
              CSV
            </a>
            <a
              href={getExportUrl(overview.owner, overview.name, "pdf")}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-xs font-semibold hover:bg-[var(--surface-muted)]"
            >
              <FileText className="h-3.5 w-3.5" aria-hidden="true" />
              PDF
            </a>
            <a
              href={overview.html_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--accent)] px-3 py-2 text-xs font-semibold text-[var(--accent-fg)] hover:bg-[var(--accent-hover)]"
            >
              <span>GitHub</span>
              <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
            </a>
          </div>
        </div>

        {saveMessage && (
          <p role="status" className="mt-3 text-xs font-medium text-[var(--accent)]">
            {saveMessage}
          </p>
        )}
      </section>

      {/* KPI Strip */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
          <div className="flex items-center justify-between text-xs text-[var(--text-secondary)]">
            <span>Commits (12w)</span>
            <GitCommit className="h-4 w-4" aria-hidden="true" />
          </div>
          <p className="mt-2 text-2xl font-bold">{commits.commits_last_12_weeks.toLocaleString()}</p>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">
            {commits.commits_last_4_weeks} in last 4 weeks
          </p>
        </div>

        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
          <div className="flex items-center justify-between text-xs text-[var(--text-secondary)]">
            <span>Bus Factor (50%)</span>
            <Users className="h-4 w-4" aria-hidden="true" />
          </div>
          <p className="mt-2 text-2xl font-bold">{contributors.bus_factor_50_percent}</p>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">
            {contributors.total_contributors_sampled} contributors sampled
          </p>
        </div>

        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
          <div className="flex items-center justify-between text-xs text-[var(--text-secondary)]">
            <span>PR Merge Rate</span>
            <GitPullRequest className="h-4 w-4" aria-hidden="true" />
          </div>
          <p className="mt-2 text-2xl font-bold">{pull_requests.merge_rate_percent}%</p>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">
            Median merge:{" "}
            {pull_requests.median_merge_hours !== null
              ? `${pull_requests.median_merge_hours}h`
              : "N/A"}
          </p>
        </div>

        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
          <div className="flex items-center justify-between text-xs text-[var(--text-secondary)]">
            <span>Documentation</span>
            <Activity className="h-4 w-4" aria-hidden="true" />
          </div>
          <p className="mt-2 text-2xl font-bold">{documentation.score}/100</p>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">
            {overview.open_issues_count.toLocaleString()} open issues
          </p>
        </div>
      </section>

      {/* Engineering Insights Strip */}
      {insights && insights.length > 0 && (
        <section aria-label="Engineering Insights" className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5">
          <div className="flex items-center gap-2 text-sm font-semibold">
            <Sparkles className="h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
            <h2>Repository Intelligence & Insights</h2>
          </div>
          <div className="mt-3 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {insights.map((ins) => {
              const badgeCls =
                ins.severity === "positive"
                  ? "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
                  : ins.severity === "risk"
                    ? "bg-rose-500/10 text-rose-700 dark:text-rose-300"
                    : "bg-amber-500/10 text-amber-700 dark:text-amber-300";
              return (
                <div key={ins.id} className="rounded-xl border border-[var(--border)] bg-[var(--bg)] p-3.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[11px] font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
                      {ins.category}
                    </span>
                    <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${badgeCls}`}>
                      {ins.severity}
                    </span>
                  </div>
                  <p className="mt-1.5 text-sm font-semibold">{ins.title}</p>
                  <p className="mt-1 text-xs text-[var(--text-secondary)]">{ins.summary}</p>
                </div>
              );
            })}
          </div>
        </section>
      )}

      {/* Tabs */}
      <div
        role="tablist"
        aria-label="Repository analytics sections"
        className="flex flex-wrap gap-2 border-b border-[var(--border)] pb-2"
      >
        {(
          [
            { id: "overview", label: "Commits & Languages" },
            { id: "contributors", label: "Contributors" },
            { id: "issues", label: "Issues & Pull Requests" },
            { id: "health", label: "Health & Documentation" },
          ] as { id: TabId; label: string }[]
        ).map((t) => (
          <button
            key={t.id}
            role="tab"
            type="button"
            aria-selected={tab === t.id}
            onClick={() => setTab(t.id)}
            className={`rounded-lg px-4 py-2 text-sm font-medium transition-colors ${
              tab === t.id
                ? "bg-[var(--accent)] text-[var(--accent-fg)]"
                : "text-[var(--text-secondary)] hover:bg-[var(--surface-muted)] hover:text-[var(--text-primary)]"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Tab 1: Overview & Activity */}
      {tab === "overview" && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-base font-semibold">Weekly Commit Activity ({commitWeeks} Weeks)</h2>
                  <p className="text-xs text-[var(--text-secondary)] mt-0.5">
                    {commits.stats_pending
                      ? "GitHub is currently computing commit statistics; refresh in a few seconds."
                      : "Total commits per week across the default branch."}
                  </p>
                </div>
                <div className="inline-flex rounded-lg border border-[var(--border)] bg-[var(--bg)] p-0.5 text-xs">
                  {([4, 12, 26] as const).map((w) => (
                    <button
                      key={w}
                      type="button"
                      onClick={() => setCommitWeeks(w)}
                      className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                        commitWeeks === w
                          ? "bg-[var(--accent)] text-[var(--accent-fg)]"
                          : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                      }`}
                    >
                      {w}w
                    </button>
                  ))}
                </div>
              </div>
              <div className="mt-4 h-64 w-full">
                {visibleWeeklyCommits.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={visibleWeeklyCommits}>
                      <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                      <XAxis dataKey="week_start" tick={{ fontSize: 11 }} minTickGap={24} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={tooltipStyle} />
                      <Area
                        type="monotone"
                        dataKey="commits"
                        stroke="#0ea5e9"
                        fill="#0ea5e9"
                        fillOpacity={0.2}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="h-full flex items-center justify-center text-sm text-[var(--text-secondary)]">
                    No weekly commit data available.
                  </div>
                )}
              </div>
            </div>

            <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
              <h2 className="text-base font-semibold">Language Distribution</h2>
              <p className="text-xs text-[var(--text-secondary)] mt-0.5">
                Byte-weighted share across repository source files.
              </p>
              <div className="mt-4 h-64 w-full">
                {languages.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={languages.slice(0, 7)} layout="vertical" margin={{ left: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                      <XAxis type="number" unit="%" tick={{ fontSize: 11 }} />
                      <YAxis type="category" dataKey="name" width={90} tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={tooltipStyle} formatter={(val: number) => `${val}%`} />
                      <Bar dataKey="percentage" fill="#0ea5e9" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="h-full flex items-center justify-center text-sm text-[var(--text-secondary)]">
                    No language breakdown detected.
                  </div>
                )}
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
            <h2 className="text-base font-semibold">Recent Commits</h2>
            <div className="mt-4 divide-y divide-[var(--border)]">
              {commits.recent_commits.length === 0 ? (
                <p className="text-sm text-[var(--text-secondary)] py-4">No recent commits returned.</p>
              ) : (
                commits.recent_commits.map((c) => (
                  <div key={c.sha} className="py-3 flex items-center justify-between gap-4">
                    <div className="min-w-0">
                      <a
                        href={c.html_url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-sm font-medium hover:text-[var(--accent)] truncate block"
                      >
                        {c.message}
                      </a>
                      <p className="text-xs text-[var(--text-secondary)] mt-0.5">
                        {c.author_login || c.author_name} · {c.date.slice(0, 10)}
                      </p>
                    </div>
                    <code className="shrink-0 rounded bg-[var(--surface-muted)] px-2 py-1 text-xs font-mono">
                      {c.short_sha}
                    </code>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Contributors */}
      {tab === "contributors" && (
        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold">Top Contributors (Non-Bot)</h2>
              <p className="text-xs text-[var(--text-secondary)]">
                Top contributor holds {contributors.top_contributor_share_percent}% of sampled commits.
              </p>
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-[var(--border)] text-xs text-[var(--text-secondary)]">
                <tr>
                  <th className="py-2 pr-4">Contributor</th>
                  <th className="py-2 pr-4">Commits</th>
                  <th className="py-2">Share</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {contributors.contributors.map((c) => (
                  <tr key={c.login}>
                    <td className="py-3 pr-4">
                      <a
                        href={c.html_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-2.5 font-medium hover:text-[var(--accent)]"
                      >
                        {c.avatar_url && (
                          <img src={c.avatar_url} alt={c.login} className="h-6 w-6 rounded-full" />
                        )}
                        <span>{c.login}</span>
                      </a>
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs">{c.contributions.toLocaleString()}</td>
                    <td className="py-3">
                      <div className="flex items-center gap-2">
                        <div className="h-2 w-28 rounded-full bg-[var(--surface-muted)] overflow-hidden">
                          <div
                            className="h-full bg-[var(--accent)]"
                            style={{ width: `${Math.min(100, c.share_percent)}%` }}
                          />
                        </div>
                        <span className="text-xs text-[var(--text-secondary)]">{c.share_percent}%</span>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 3: Issues & PRs */}
      {tab === "issues" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold">Recent Issues</h2>
              <span className="text-xs text-[var(--text-secondary)]">
                Median close: {issues.median_close_hours !== null ? `${issues.median_close_hours}h` : "N/A"}
              </span>
            </div>
            <div className="divide-y divide-[var(--border)]">
              {issues.recent_issues.length === 0 ? (
                <p className="text-sm text-[var(--text-secondary)] py-4">No recent issues found.</p>
              ) : (
                issues.recent_issues.map((issue) => (
                  <div key={issue.number} className="py-3">
                    <div className="flex items-start justify-between gap-2">
                      <a
                        href={issue.html_url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-sm font-medium hover:text-[var(--accent)]"
                      >
                        #{issue.number} {issue.title}
                      </a>
                      <span
                        className={`shrink-0 inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium ${
                          issue.state === "open"
                            ? "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
                            : "bg-[var(--surface-muted)] text-[var(--text-secondary)]"
                        }`}
                      >
                        <AlertCircle className="h-3 w-3" aria-hidden="true" />
                        {issue.state}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-[var(--text-secondary)]">
                      {issue.author || "unknown"} · {issue.comments} comments
                    </p>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold">Recent Pull Requests</h2>
              <span className="text-xs text-[var(--text-secondary)]">
                Merge rate: {pull_requests.merge_rate_percent}%
              </span>
            </div>
            <div className="divide-y divide-[var(--border)]">
              {pull_requests.recent_prs.length === 0 ? (
                <p className="text-sm text-[var(--text-secondary)] py-4">No recent pull requests found.</p>
              ) : (
                pull_requests.recent_prs.map((pr) => (
                  <div key={pr.number} className="py-3">
                    <div className="flex items-start justify-between gap-2">
                      <a
                        href={pr.html_url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-sm font-medium hover:text-[var(--accent)]"
                      >
                        #{pr.number} {pr.title}
                      </a>
                      <span
                        className={`shrink-0 inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium ${
                          pr.merged
                            ? "bg-sky-500/10 text-sky-700 dark:text-sky-300"
                            : pr.state === "open"
                              ? "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
                              : "bg-[var(--surface-muted)] text-[var(--text-secondary)]"
                        }`}
                      >
                        <GitPullRequest className="h-3 w-3" aria-hidden="true" />
                        {pr.merged ? "merged" : pr.state}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-[var(--text-secondary)]">
                      {pr.author || "unknown"} · {pr.created_at.slice(0, 10)}
                    </p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* Tab 4: Health & Documentation */}
      {tab === "health" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold">Health Score Breakdown</h2>
              <HealthBadge score={health.total_score} grade={health.grade} />
            </div>
            <div className="space-y-3">
              {health.criteria.map((c) => (
                <div key={c.name} className="rounded-lg border border-[var(--border)] p-3.5">
                  <div className="flex items-center justify-between text-sm font-medium">
                    <span>{c.name}</span>
                    <span>
                      {c.score}/{c.max_score}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-[var(--text-secondary)]">{c.detail}</p>
                </div>
              ))}
            </div>
            {health.recommendations.length > 0 && (
              <div className="pt-2">
                <h3 className="text-sm font-semibold">Recommendations</h3>
                <ul className="mt-2 list-disc pl-5 space-y-1 text-xs text-[var(--text-secondary)]">
                  {health.recommendations.map((rec) => (
                    <li key={rec}>{rec}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold">Documentation & Governance</h2>
              <span className="text-sm font-semibold">{documentation.score}/100</span>
            </div>
            <div className="divide-y divide-[var(--border)]">
              {documentation.checks.map((chk) => (
                <div key={chk.key} className="py-3 flex items-start justify-between gap-3">
                  <div className="flex items-start gap-2.5">
                    {chk.present ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-500 shrink-0 mt-0.5" aria-hidden="true" />
                    ) : (
                      <XCircle className="h-4 w-4 text-rose-500 shrink-0 mt-0.5" aria-hidden="true" />
                    )}
                    <div>
                      <p className="text-sm font-medium">{chk.label}</p>
                      <p className="text-xs text-[var(--text-secondary)]">{chk.details}</p>
                    </div>
                  </div>
                  <span className="text-xs font-semibold">
                    {chk.present ? "Pass" : "Missing"}
                  </span>
                </div>
              ))}
            </div>
            {documentation.readme_headings.length > 0 && (
              <div className="pt-3 border-t border-[var(--border)]">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
                  Detected README Outline
                </h3>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {documentation.readme_headings.slice(0, 10).map((h, i) => (
                    <span
                      key={`${h}-${i}`}
                      className="rounded-md bg-[var(--surface-muted)] px-2 py-0.5 text-xs text-[var(--text-secondary)]"
                    >
                      {h}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          {releases && (
            <div className="lg:col-span-2 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-base font-semibold inline-flex items-center gap-2">
                  <Tag className="h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
                  Recent Releases
                </h2>
                <span className="text-xs text-[var(--text-secondary)]">
                  {releases.latest_tag
                    ? `Latest: ${releases.latest_tag} (${releases.days_since_last_release ?? "?"}d ago)`
                    : "No published releases"}
                </span>
              </div>
              {releases.recent_releases.length > 0 && (
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                  {releases.recent_releases.slice(0, 6).map((rel) => (
                    <a
                      key={rel.tag_name}
                      href={rel.html_url}
                      target="_blank"
                      rel="noreferrer"
                      className="rounded-lg border border-[var(--border)] p-3 hover:border-[var(--accent)] transition-colors"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-xs font-semibold text-[var(--accent)]">
                          {rel.tag_name}
                        </span>
                        {rel.prerelease && (
                          <span className="rounded bg-amber-500/10 px-1.5 py-0.5 text-[10px] font-medium text-amber-600 dark:text-amber-400">
                            Pre-release
                          </span>
                        )}
                      </div>
                      <p className="mt-1 truncate text-xs font-medium">{rel.name}</p>
                      <p className="mt-0.5 text-[11px] text-[var(--text-secondary)]">
                        {rel.published_at.slice(0, 10)}
                      </p>
                    </a>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
