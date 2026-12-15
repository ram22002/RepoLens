"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import { GitCompare, Plus, Trash2 } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "@/lib/api";
import type { RepoComparisonEntry } from "@/lib/types";
import { EmptyState, ErrorState, HealthBadge } from "@/components/States";

function CompareContent() {
  const searchParams = useSearchParams();
  const initialParam = searchParams.get("repos");

  const [inputs, setInputs] = useState<string[]>(() => {
    if (initialParam) {
      return [initialParam, "fastapi/fastapi"];
    }
    return ["fastapi/fastapi", "pallets/flask"];
  });
  const [entries, setEntries] = useState<RepoComparisonEntry[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runCompare = useCallback(async (repos: string[]) => {
    const cleaned = repos.map((r) => r.trim()).filter(Boolean);
    if (cleaned.length < 2) {
      setError("Enter at least 2 repositories in owner/name format.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await api.compareRepos(cleaned);
      setEntries(res.entries);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to compare repositories");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (initialParam) {
      void runCompare([initialParam, "fastapi/fastapi"]);
    }
  }, [initialParam, runCompare]);

  const chartData = entries.map((e) => ({
    name: e.full_name,
    "Health Score": e.health_score,
    "Docs Score": e.documentation_score,
    "PR Merge %": e.pr_merge_rate_percent,
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Compare Repositories</h1>
        <p className="mt-1 text-sm text-[var(--text-secondary)]">
          Evaluate 2 to 3 repositories side-by-side across health, velocity, bus factor, and maintenance.
        </p>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          void runCompare(inputs);
        }}
        className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 space-y-4"
      >
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {inputs.map((val, idx) => (
            <div key={idx} className="flex items-center gap-2">
              <input
                type="text"
                value={val}
                onChange={(e) => {
                  const next = [...inputs];
                  next[idx] = e.target.value;
                  setInputs(next);
                }}
                placeholder="owner/repository"
                aria-label={`Repository ${idx + 1}`}
                className="w-full rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-sm font-mono focus:border-[var(--accent)] focus:outline-none"
              />
              {inputs.length > 2 && (
                <button
                  type="button"
                  onClick={() => setInputs(inputs.filter((_, i) => i !== idx))}
                  aria-label={`Remove repository ${idx + 1}`}
                  className="rounded-lg p-2 text-[var(--text-secondary)] hover:bg-[var(--surface-muted)]"
                >
                  <Trash2 className="h-4 w-4" aria-hidden="true" />
                </button>
              )}
            </div>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {inputs.length < 3 && (
            <button
              type="button"
              onClick={() => setInputs([...inputs, ""])}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border)] px-3 py-2 text-xs font-semibold hover:bg-[var(--surface-muted)]"
            >
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              Add Repository
            </button>
          )}
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-lg bg-[var(--accent)] px-4 py-2 text-sm font-semibold text-[var(--accent-fg)] hover:bg-[var(--accent-hover)] disabled:opacity-50"
          >
            <GitCompare className="h-4 w-4" aria-hidden="true" />
            {loading ? "Comparing..." : "Compare"}
          </button>
        </div>
      </form>

      {error && <ErrorState title="Comparison failed" message={error} onRetry={() => void runCompare(inputs)} />}

      {!loading && !error && entries.length === 0 && (
        <EmptyState
          title="Ready to compare"
          description="Enter 2 or 3 GitHub repositories above and click Compare to view side-by-side metrics."
        />
      )}

      {!loading && entries.length > 0 && (
        <div className="space-y-6">
          <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
            <h2 className="text-base font-semibold">Health, Documentation & PR Merge Comparison</h2>
            <div className="mt-4 h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "var(--surface)",
                      borderColor: "var(--border)",
                      borderRadius: "0.75rem",
                      color: "var(--text-primary)",
                      fontSize: "12px",
                    }}
                  />
                  <Legend />
                  <Bar dataKey="Health Score" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Docs Score" fill="#10b981" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="PR Merge %" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-[var(--border)] text-xs text-[var(--text-secondary)]">
                <tr>
                  <th className="py-2 pr-4">Metric</th>
                  {entries.map((e) => (
                    <th key={e.full_name} className="py-2 pr-4">
                      <Link href={`/repo/${e.full_name}`} className="text-[var(--accent)] hover:underline">
                        {e.full_name}
                      </Link>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                <tr>
                  <td className="py-3 pr-4 font-medium">Health Score</td>
                  {entries.map((e) => (
                    <td key={e.full_name} className="py-3 pr-4">
                      <HealthBadge score={e.health_score} grade={e.grade} />
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-medium">Stars</td>
                  {entries.map((e) => (
                    <td key={e.full_name} className="py-3 pr-4 font-mono text-xs">
                      {e.stars.toLocaleString()}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-medium">Forks</td>
                  {entries.map((e) => (
                    <td key={e.full_name} className="py-3 pr-4 font-mono text-xs">
                      {e.forks.toLocaleString()}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-medium">Commits (12w)</td>
                  {entries.map((e) => (
                    <td key={e.full_name} className="py-3 pr-4 font-mono text-xs">
                      {e.commits_last_12_weeks.toLocaleString()}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-medium">Bus Factor (50%)</td>
                  {entries.map((e) => (
                    <td key={e.full_name} className="py-3 pr-4 font-mono text-xs">
                      {e.bus_factor_50_percent}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-medium">PR Merge Rate</td>
                  {entries.map((e) => (
                    <td key={e.full_name} className="py-3 pr-4 font-mono text-xs">
                      {e.pr_merge_rate_percent}%
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-medium">Median Issue Close</td>
                  {entries.map((e) => (
                    <td key={e.full_name} className="py-3 pr-4 font-mono text-xs">
                      {e.median_issue_close_hours !== null ? `${e.median_issue_close_hours}h` : "N/A"}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-medium">Primary Language</td>
                  {entries.map((e) => (
                    <td key={e.full_name} className="py-3 pr-4">
                      {e.language || "N/A"}
                    </td>
                  ))}
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

export default function ComparePage() {
  return (
    <Suspense fallback={<div className="h-48 animate-pulse rounded-xl bg-[var(--surface)]" />}>
      <CompareContent />
    </Suspense>
  );
}
