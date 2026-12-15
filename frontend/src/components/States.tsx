"use client";

import { AlertTriangle, Inbox, RefreshCw } from "lucide-react";

export function DashboardSkeleton() {
  return (
    <div className="space-y-6" role="status" aria-busy="true" aria-label="Loading repository analytics">
      <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-6 animate-pulse">
        <div className="h-6 w-64 rounded bg-[var(--surface-muted)]" />
        <div className="mt-3 h-4 w-96 max-w-full rounded bg-[var(--surface-muted)]" />
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div
            key={i}
            className="h-28 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 animate-pulse"
          >
            <div className="h-4 w-24 rounded bg-[var(--surface-muted)]" />
            <div className="mt-4 h-7 w-20 rounded bg-[var(--surface-muted)]" />
          </div>
        ))}
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="h-72 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 animate-pulse" />
        <div className="h-72 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 animate-pulse" />
      </div>
    </div>
  );
}

export function SearchSkeleton() {
  return (
    <div
      className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4"
      role="status"
      aria-busy="true"
      aria-label="Searching repositories"
    >
      {Array.from({ length: 6 }).map((_, i) => (
        <div
          key={i}
          className="h-44 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 animate-pulse"
        >
          <div className="h-5 w-44 rounded bg-[var(--surface-muted)]" />
          <div className="mt-3 h-4 w-full rounded bg-[var(--surface-muted)]" />
          <div className="mt-2 h-4 w-3/4 rounded bg-[var(--surface-muted)]" />
          <div className="mt-6 h-4 w-32 rounded bg-[var(--surface-muted)]" />
        </div>
      ))}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div
      role="status"
      className="rounded-xl border border-dashed border-[var(--border)] bg-[var(--surface)] p-10 text-center"
    >
      <Inbox className="mx-auto h-10 w-10 text-[var(--text-secondary)]" aria-hidden="true" />
      <h3 className="mt-3 text-base font-semibold">{title}</h3>
      <p className="mt-1 text-sm text-[var(--text-secondary)] max-w-md mx-auto">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

export function ErrorState({
  title = "Unable to load data",
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div
      role="alert"
      className="rounded-xl border border-rose-500/30 bg-rose-500/5 p-6 text-center sm:text-left sm:flex sm:items-center sm:justify-between gap-4"
    >
      <div className="flex items-start gap-3">
        <AlertTriangle className="h-5 w-5 text-rose-500 shrink-0 mt-0.5" aria-hidden="true" />
        <div>
          <h3 className="text-sm font-semibold text-rose-600 dark:text-rose-400">{title}</h3>
          <p className="mt-1 text-sm text-[var(--text-secondary)]">{message}</p>
        </div>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-4 sm:mt-0 inline-flex items-center gap-2 rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3.5 py-2 text-sm font-medium hover:bg-[var(--surface-muted)] focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
        >
          <RefreshCw className="h-4 w-4" aria-hidden="true" />
          Retry
        </button>
      )}
    </div>
  );
}

export function HealthBadge({ score, grade }: { score: number; grade: string }) {
  const palette =
    score >= 80
      ? "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/30"
      : score >= 60
        ? "bg-amber-500/10 text-amber-700 dark:text-amber-300 border-amber-500/30"
        : "bg-rose-500/10 text-rose-700 dark:text-rose-300 border-rose-500/30";

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${palette}`}
    >
      <span>Grade {grade}</span>
      <span aria-hidden="true">·</span>
      <span>{score}/100</span>
    </span>
  );
}
