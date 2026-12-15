"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Github, Star, Trash2 } from "lucide-react";
import { api, getGitHubLoginUrl } from "@/lib/api";
import type { SavedRepository } from "@/lib/types";
import { useAuth } from "@/components/AuthProvider";
import { EmptyState, ErrorState } from "@/components/States";

export default function SavedPage() {
  const { authenticated, oauth_configured, loading: authLoading } = useAuth();
  const [items, setItems] = useState<SavedRepository[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [noteDraft, setNoteDraft] = useState("");

  const loadSaved = useCallback(async () => {
    if (!authenticated) return;
    setLoading(true);
    setError(null);
    try {
      setItems(await api.listSaved());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load saved repositories");
    } finally {
      setLoading(false);
    }
  }, [authenticated]);

  useEffect(() => {
    if (!authLoading && authenticated) {
      void loadSaved();
    }
  }, [authLoading, authenticated, loadSaved]);

  const handleDelete = async (id: number) => {
    try {
      await api.deleteSaved(id);
      setItems((prev) => prev.filter((item) => item.id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to remove repository");
    }
  };

  const handleSaveNote = async (id: number) => {
    try {
      const updated = await api.updateSavedNotes(id, noteDraft.trim() || null);
      setItems((prev) => prev.map((item) => (item.id === id ? updated : item)));
      setEditingId(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update notes");
    }
  };

  if (authLoading) {
    return <div className="h-40 rounded-xl bg-[var(--surface)] animate-pulse" />;
  }

  if (!authenticated) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-bold tracking-tight">Saved Repositories</h1>
        <EmptyState
          title="Sign in with GitHub to save repositories"
          description="Your bookmarked repositories and health snapshots are stored securely in your RepoLens account."
          action={
            oauth_configured ? (
              <a
                href={getGitHubLoginUrl()}
                className="inline-flex items-center gap-2 rounded-lg bg-[var(--accent)] px-4 py-2 text-sm font-semibold text-[var(--accent-fg)]"
              >
                <Github className="h-4 w-4" aria-hidden="true" />
                Sign in with GitHub
              </a>
            ) : (
              <Link
                href="/settings"
                className="inline-flex items-center gap-2 rounded-lg border border-[var(--border)] px-4 py-2 text-sm font-semibold"
              >
                Configure GitHub OAuth
              </Link>
            )
          }
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Saved Repositories</h1>
        <p className="mt-1 text-sm text-[var(--text-secondary)]">
          Quick access to repositories you are tracking.
        </p>
      </div>

      {error && <ErrorState message={error} onRetry={() => void loadSaved()} />}

      {loading ? (
        <div className="h-40 rounded-xl bg-[var(--surface)] animate-pulse" />
      ) : items.length === 0 ? (
        <EmptyState
          title="No saved repositories yet"
          description="Open any repository analytics page and click Save to bookmark it here."
          action={
            <Link
              href="/"
              className="inline-flex items-center rounded-lg bg-[var(--accent)] px-4 py-2 text-sm font-semibold text-[var(--accent-fg)]"
            >
              Explore Repositories
            </Link>
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {items.map((repo) => (
            <article
              key={repo.id}
              className="flex flex-col justify-between rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <Link
                    href={`/repo/${repo.owner}/${repo.repo_name}`}
                    className="text-base font-semibold text-[var(--accent)] hover:underline break-all"
                  >
                    {repo.full_name}
                  </Link>
                  <button
                    type="button"
                    onClick={() => void handleDelete(repo.id)}
                    aria-label={`Remove ${repo.full_name} from saved`}
                    className="rounded p-1.5 text-[var(--text-secondary)] hover:bg-[var(--surface-muted)] hover:text-rose-500"
                  >
                    <Trash2 className="h-4 w-4" aria-hidden="true" />
                  </button>
                </div>
                <p className="mt-2 text-sm text-[var(--text-secondary)] line-clamp-2">
                  {repo.description || "No description"}
                </p>
                {editingId === repo.id ? (
                  <div className="mt-3 space-y-2">
                    <textarea
                      value={noteDraft}
                      onChange={(e) => setNoteDraft(e.target.value)}
                      rows={2}
                      placeholder="Add engineering notes..."
                      className="w-full rounded-lg border border-[var(--border)] bg-[var(--bg)] p-2 text-xs focus:border-[var(--accent)] focus:outline-none"
                    />
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => void handleSaveNote(repo.id)}
                        className="rounded-md bg-[var(--accent)] px-2.5 py-1 text-xs font-semibold text-[var(--accent-fg)]"
                      >
                        Save note
                      </button>
                      <button
                        type="button"
                        onClick={() => setEditingId(null)}
                        className="rounded-md border border-[var(--border)] px-2.5 py-1 text-xs"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="mt-3">
                    {repo.notes && (
                      <p className="rounded-lg bg-[var(--surface-muted)] p-2 text-xs text-[var(--text-secondary)]">
                        {repo.notes}
                      </p>
                    )}
                    <button
                      type="button"
                      onClick={() => {
                        setEditingId(repo.id);
                        setNoteDraft(repo.notes || "");
                      }}
                      className="mt-1.5 text-xs font-medium text-[var(--accent)] hover:underline"
                    >
                      {repo.notes ? "Edit note" : "+ Add note"}
                    </button>
                  </div>
                )}
              </div>
              <div className="mt-4 pt-3 border-t border-[var(--border)] flex items-center justify-between text-xs text-[var(--text-secondary)]">
                <span>{repo.language || "N/A"}</span>
                <span className="inline-flex items-center gap-1">
                  <Star className="h-3.5 w-3.5" aria-hidden="true" />
                  {repo.stars.toLocaleString()}
                </span>
                {repo.health_score !== null && <span>Health: {repo.health_score}/100</span>}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
