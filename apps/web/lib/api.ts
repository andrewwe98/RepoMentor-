const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Repository = { id: string; github_owner: string; github_name: string; selected_ref: string | null; commit_sha: string | null; status: "queued" | "processing" | "ready" | "failed"; error: string | null; created_at: string };
export type Lesson = { id: string; position: number; title: string; content: string; estimated_minutes: number; citations: { commit_sha?: string; files?: string[] } };
export type Course = { id: string; title: string; summary: string; completed_lessons: number; total_lessons: number; modules: { id: string; position: number; title: string; summary: string; lessons: Lesson[] }[] };

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${apiUrl}${path}`, { ...init, credentials: "include", headers: { "Content-Type": "application/json", ...init.headers } });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || "Something went wrong. Please try again.");
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
