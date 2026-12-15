import type {
  AuthStatusResponse,
  CompareResponse,
  FullRepoAnalytics,
  RepoSearchResponse,
  SavedRepository,
  UserPreference,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) message = String(data.detail);
    } catch {
      // ignore JSON parse error
    }
    throw new ApiError(message, res.status);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return (await res.json()) as T;
}

export function getGitHubLoginUrl(): string {
  return `${API_BASE}/api/auth/github/login`;
}

export function getExportUrl(owner: string, repo: string, format: "csv" | "pdf"): string {
  return `${API_BASE}/api/repos/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}/export?format=${format}`;
}

export const api = {
  authMe: () => request<AuthStatusResponse>("/api/auth/me"),
  logout: () => request<{ ok: boolean }>("/api/auth/logout", { method: "POST" }),

  searchRepos: (q: string, sort = "stars", order = "desc", page = 1, perPage = 12) => {
    const params = new URLSearchParams({
      q,
      sort,
      order,
      page: String(page),
      per_page: String(perPage),
    });
    return request<RepoSearchResponse>(`/api/repos/search?${params.toString()}`);
  },

  getRepoAnalytics: (owner: string, repo: string) =>
    request<FullRepoAnalytics>(
      `/api/repos/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}/analytics`
    ),

  compareRepos: (repositories: string[]) =>
    request<CompareResponse>("/api/repos/compare", {
      method: "POST",
      body: JSON.stringify({ repositories }),
    }),

  listSaved: () => request<SavedRepository[]>("/api/saved"),
  saveRepo: (payload: {
    owner: string;
    repo_name: string;
    description: string | null;
    language: string | null;
    stars: number;
    health_score: number | null;
    notes?: string | null;
  }) =>
    request<SavedRepository>("/api/saved", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateSavedNotes: (id: number, notes: string | null) =>
    request<SavedRepository>(`/api/saved/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ notes }),
    }),
  deleteSaved: (id: number) => request<void>(`/api/saved/${id}`, { method: "DELETE" }),

  getPreferences: () => request<UserPreference>("/api/preferences"),
  updatePreferences: (payload: Partial<UserPreference>) =>
    request<UserPreference>("/api/preferences", {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
};
