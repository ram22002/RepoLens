"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import {
  ArrowRight,
  GitFork,
  Scale,
  Search,
  Star,
  AlertCircle,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";
import { api } from "@/lib/api";
import type { RepoSearchItem, RateLimitInfo } from "@/lib/types";
import { EmptyState, ErrorState, SearchSkeleton } from "@/components/States";

const FEATURED_REPOS = [
  "fastapi/fastapi",
  "vercel/next.js",
  "tailwindlabs/tailwindcss",
  "pydantic/pydantic",
];

function ExploreContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const initialQ = searchParams.get("q") || "";

  const [query, setQuery] = useState(initialQ);
  const [sort, setSort] = useState<"stars" | "forks" | "updated">("stars");
  const [page, setPage] = useState(1);
  const [items, setItems] = useState<RepoSearchItem[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [rateLimit, setRateLimit] = useState<RateLimitInfo | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasSearched, setHasSearched] = useState(false);

  const runSearch = useCallback(
    async (q: string, sortBy: string, pageNum: number) => {
      if (!q.trim()) return;
      setLoading(true);
      setError(null);
      setHasSearched(true);
      try {
        const res = await api.searchRepos(q.trim(), sortBy, "desc", pageNum, 12);
        setItems(res.items);
        setTotalCount(res.total_count);
        setRateLimit(res.rate_limit);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to search repositories");
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    if (initialQ) {
      setQuery(initialQ);
      void runSearch(initialQ, sort, 1);
    }
  }, [initialQ, runSearch, sort]);

  const onSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;
    if (/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(trimmed)) {
      router.push(`/repo/${trimmed}`);
      return;
    }
    setPage(1);
    void runSearch(trimmed, sort, 1);
  };

  return (
    <div className="space-y-8">
      {/* Search-First Hero */}
      <section className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 sm:p-10">
        <div className="max-w-3xl">
          <p className="text-xs font-semibold uppercase tracking-wider text-[var(--accent)]">
            GitHub Repository Intelligence
          </p>
          <h1 className="mt-2 text-2xl sm:text-3xl font-bold tracking-tight">
            Inspect repository health, velocity, and maintainer dynamics
          </h1>
          <p className="mt-2 text-sm sm:text-base text-[var(--text-secondary)]">
            Search any public GitHub repository by keyword or jump directly to{" "}
            <code className="rounded bg-[var(--surface-muted)] px-1.5 py-0.5 text-xs font-mono">
              owner/repository
            </code>
            .
          </p>

          <form onSubmit={onSubmit} className="mt-6 flex flex-col sm:flex-row gap-3">
            <div className="relative flex-1">
              <Search
                className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-[var(--text-secondary)]"
                aria-hidden="true"
              />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search repositories (e.g. fastapi, react, or vercel/next.js)"
                aria-label="Search GitHub repositories"
                className="w-full rounded-xl border border-[var(--border)] bg-[var(--bg)] pl-10 pr-4 py-3 text-sm focus:border-[var(--accent)] focus:outline-none"
              />
            </div>

            <select
              value={sort}
              onChange={(e) => {
                const next = e.target.value as "stars" | "forks" | "updated";
                setSort(next);
                if (query.trim() && hasSearched) {
                  void runSearch(query, next, 1);
                }
              }}
              aria-label="Sort repositories by"
              className="rounded-xl border border-[var(--border)] bg-[var(--bg)] px-3.5 py-3 text-sm focus:border-[var(--accent)] focus:outline-none"
            >
              <option value="stars">Most Stars</option>
              <option value="forks">Most Forks</option>
              <option value="updated">Recently Updated</option>
            </select>

            <button
              type="submit"
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-[var(--accent)] px-5 py-3 text-sm font-semibold text-[var(--accent-fg)] hover:bg-[var(--accent-hover)] transition-colors"
            >
              <span>Search</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          </form>

          <div className="mt-4 flex flex-wrap items-center gap-2 text-xs">
            <span className="text-[var(--text-secondary)]">Quick analyze:</span>
            {FEATURED_REPOS.map((slug) => (
              <Link
                key={slug}
                href={`/repo/${slug}`}
                className="rounded-full border border-[var(--border)] bg-[var(--surface-muted)] px-3 py-1 font-mono hover:border-[var(--accent)] transition-colors"
              >
                {slug}
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* Results Header */}
      {hasSearched && !loading && !error && (
        <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-[var(--text-secondary)]">
          <span>
            Showing page {page} ({totalCount.toLocaleString()} indexed matches)
          </span>
          {rateLimit?.remaining !== null && rateLimit?.remaining !== undefined && (
            <span>
              GitHub API quota: {rateLimit.remaining}/{rateLimit.limit} remaining
            </span>
          )}
        </div>
      )}

      {/* Results Grid / States */}
      {loading && <SearchSkeleton />}

      {!loading && error && (
        <ErrorState
          title="Search failed"
          message={error}
          onRetry={() => void runSearch(query, sort, page)}
        />
      )}

      {!loading && !error && hasSearched && items.length === 0 && (
        <EmptyState
          title="No repositories found"
          description="Try broadening your search keywords or checking the owner/repo spelling."
        />
      )}

      {!loading && !error && items.length > 0 && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {items.map((repo) => (
              <article
                key={repo.id}
                className="flex flex-col justify-between rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 hover:border-[var(--accent)]/60 transition-colors"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <Link
                      href={`/repo/${repo.owner}/${repo.name}`}
                      className="text-base font-semibold text-[var(--accent)] hover:underline break-all"
                    >
                      {repo.full_name}
                    </Link>
                    {repo.archived && (
                      <span className="shrink-0 rounded bg-amber-500/10 px-2 py-0.5 text-[11px] font-medium text-amber-600 dark:text-amber-400">
                        Archived
                      </span>
                    )}
                  </div>
                  <p className="mt-2 text-sm text-[var(--text-secondary)] line-clamp-2">
                    {repo.description || "No repository description provided."}
                  </p>
                </div>

                <div className="mt-5 pt-4 border-t border-[var(--border)] flex items-center justify-between gap-2 text-xs text-[var(--text-secondary)]">
                  <div className="flex items-center gap-3 flex-wrap">
                    {repo.language && (
                      <span className="font-medium text-[var(--text-primary)]">{repo.language}</span>
                    )}
                    <span className="inline-flex items-center gap-1" title="Stars">
                      <Star className="h-3.5 w-3.5" aria-hidden="true" />
                      {repo.stars.toLocaleString()}
                    </span>
                    <span className="inline-flex items-center gap-1" title="Forks">
                      <GitFork className="h-3.5 w-3.5" aria-hidden="true" />
                      {repo.forks.toLocaleString()}
                    </span>
                    <span className="inline-flex items-center gap-1" title="Open Issues">
                      <AlertCircle className="h-3.5 w-3.5" aria-hidden="true" />
                      {repo.open_issues.toLocaleString()}
                    </span>
                    {repo.license_name && (
                      <span className="inline-flex items-center gap-1">
                        <Scale className="h-3.5 w-3.5" aria-hidden="true" />
                        {repo.license_name}
                      </span>
                    )}
                  </div>
                  <Link
                    href={`/repo/${repo.owner}/${repo.name}`}
                    className="shrink-0 font-semibold text-[var(--accent)] hover:underline"
                  >
                    Analyze →
                  </Link>
                </div>
              </article>
            ))}
          </div>

          {/* Pagination */}
          <div className="flex items-center justify-center gap-3">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => {
                const next = page - 1;
                setPage(next);
                void runSearch(query, sort, next);
              }}
              className="inline-flex items-center gap-1 rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-sm disabled:opacity-40"
            >
              <ChevronLeft className="h-4 w-4" aria-hidden="true" />
              Previous
            </button>
            <span className="text-sm text-[var(--text-secondary)]">Page {page}</span>
            <button
              type="button"
              disabled={page * 12 >= totalCount}
              onClick={() => {
                const next = page + 1;
                setPage(next);
                void runSearch(query, sort, next);
              }}
              className="inline-flex items-center gap-1 rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-sm disabled:opacity-40"
            >
              Next
              <ChevronRight className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </>
      )}
    </div>
  );
}

export default function HomePage() {
  return (
    <Suspense fallback={<SearchSkeleton />}>
      <ExploreContent />
    </Suspense>
  );
}
