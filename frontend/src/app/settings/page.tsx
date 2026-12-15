"use client";

import { useEffect, useState } from "react";
import { Github, Save } from "lucide-react";
import { api, getGitHubLoginUrl } from "@/lib/api";
import { useAuth } from "@/components/AuthProvider";
import { useTheme, type ThemeMode } from "@/components/ThemeProvider";

export default function SettingsPage() {
  const { authenticated, oauth_configured, user } = useAuth();
  const { theme, setTheme } = useTheme();
  const [timeframe, setTimeframe] = useState(90);
  const [compact, setCompact] = useState(false);
  const [status, setStatus] = useState<string | null>(null);

  useEffect(() => {
    if (!authenticated) return;
    api
      .getPreferences()
      .then((prefs) => {
        setTheme(prefs.theme);
        setTimeframe(prefs.default_timeframe_days);
        setCompact(prefs.compact_mode);
      })
      .catch(() => {
        // fallback to local preferences
      });
  }, [authenticated, setTheme]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setStatus(null);
    if (!authenticated) {
      setStatus("Theme preference saved locally. Sign in with GitHub to sync across devices.");
      return;
    }
    try {
      await api.updatePreferences({
        theme,
        default_timeframe_days: timeframe,
        compact_mode: compact,
      });
      setStatus("Preferences saved to your account.");
    } catch (err) {
      setStatus(err instanceof Error ? err.message : "Failed to save preferences.");
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Preferences & Account</h1>
        <p className="mt-1 text-sm text-[var(--text-secondary)]">
          Manage appearance, analytics defaults, and your GitHub OAuth connection.
        </p>
      </div>

      <section className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 space-y-3">
        <h2 className="text-base font-semibold">GitHub Authentication</h2>
        {authenticated && user ? (
          <p className="text-sm text-[var(--text-secondary)]">
            Signed in as <strong className="text-[var(--text-primary)]">@{user.login}</strong>. API
            requests use your encrypted OAuth token (5,000 requests/hour).
          </p>
        ) : (
          <div className="space-y-3">
            <p className="text-sm text-[var(--text-secondary)]">
              {oauth_configured
                ? "Sign in with GitHub to unlock 5,000 req/hr quota, saved repositories, and synced preferences."
                : "GitHub OAuth environment variables (GITHUB_CLIENT_ID / GITHUB_CLIENT_SECRET) are not configured on the backend yet. Public unauthenticated analytics still work."}
            </p>
            {oauth_configured && (
              <a
                href={getGitHubLoginUrl()}
                className="inline-flex items-center gap-2 rounded-lg bg-[var(--accent)] px-4 py-2 text-sm font-semibold text-[var(--accent-fg)]"
              >
                <Github className="h-4 w-4" aria-hidden="true" />
                Connect GitHub Account
              </a>
            )}
          </div>
        )}
      </section>

      <form
        onSubmit={(e) => void handleSave(e)}
        className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 space-y-5"
      >
        <div>
          <label htmlFor="theme-select" className="block text-sm font-medium">
            Color Theme
          </label>
          <select
            id="theme-select"
            value={theme}
            onChange={(e) => setTheme(e.target.value as ThemeMode)}
            className="mt-1.5 w-full rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-sm"
          >
            <option value="system">System Default</option>
            <option value="light">Light</option>
            <option value="dark">Dark</option>
          </select>
        </div>

        <div>
          <label htmlFor="timeframe-select" className="block text-sm font-medium">
            Default Analytics Window
          </label>
          <select
            id="timeframe-select"
            value={timeframe}
            onChange={(e) => setTimeframe(Number(e.target.value))}
            className="mt-1.5 w-full rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-sm"
          >
            <option value={30}>30 days</option>
            <option value={90}>90 days</option>
            <option value={180}>180 days</option>
          </select>
        </div>

        <label className="flex items-center gap-2.5 text-sm">
          <input
            type="checkbox"
            checked={compact}
            onChange={(e) => setCompact(e.target.checked)}
            className="h-4 w-4 rounded border-[var(--border)]"
          />
          <span>Use compact table density</span>
        </label>

        <div className="flex items-center gap-3">
          <button
            type="submit"
            className="inline-flex items-center gap-2 rounded-lg bg-[var(--accent)] px-4 py-2 text-sm font-semibold text-[var(--accent-fg)] hover:bg-[var(--accent-hover)]"
          >
            <Save className="h-4 w-4" aria-hidden="true" />
            Save Preferences
          </button>
          {status && (
            <span role="status" className="text-xs text-[var(--text-secondary)]">
              {status}
            </span>
          )}
        </div>
      </form>
    </div>
  );
}
