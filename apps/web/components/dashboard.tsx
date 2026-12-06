"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { api, Repository } from "@/lib/api";

type DashboardData = { repositories: Repository[]; completed_lessons: number };

export function Dashboard() {
  const [data, setData] = useState<DashboardData>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function load() { try { setData(await api<DashboardData>("/dashboard")); } catch { setError("Please sign in to view your dashboard."); } }
  useEffect(() => { void load(); }, []);
  async function importRepository(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    try { await api<Repository>("/repositories", { method: "POST", body: JSON.stringify({ url: form.get("url"), ref: form.get("ref") || null }) }); formElement.reset(); await load(); }
    catch (caught) { setError(caught instanceof Error ? caught.message : "Could not import repository."); }
    finally { setBusy(false); }
  }
  if (!data && error) return <main className="mx-auto max-w-6xl px-6 py-14"><h1 className="text-3xl font-bold">Your dashboard</h1><p className="mt-4 text-red-700">{error}</p><Link className="mt-6 inline-block underline" href="/login">Sign in</Link></main>;
  return <main className="mx-auto max-w-6xl px-6 py-12"><div className="flex flex-wrap items-end justify-between gap-4"><div><p className="font-semibold text-emerald-700">LEARNING DASHBOARD</p><h1 className="text-4xl font-bold">Your codebase courses</h1></div><p className="rounded-full bg-emerald-100 px-4 py-2 text-sm font-semibold">{data?.completed_lessons ?? 0} lessons completed</p></div>
    <section className="mt-10 rounded-xl border border-slate-200 bg-white p-6"><h2 className="text-xl font-bold">Import a GitHub repository</h2><p className="mt-1 text-sm text-slate-600">Public HTTPS repositories only. RepoMentor will never execute its code.</p><form onSubmit={importRepository} className="mt-5 grid gap-3 md:grid-cols-[1fr_12rem_auto]"><input required name="url" type="url" placeholder="https://github.com/owner/repository" className="rounded-md border border-slate-300 p-3" /><input name="ref" placeholder="Branch or tag (optional)" className="rounded-md border border-slate-300 p-3" /><button disabled={busy} className="rounded-md bg-slate-900 px-5 py-3 font-semibold text-white disabled:opacity-50">{busy ? "Importing…" : "Import"}</button></form>{error && <p role="alert" className="mt-3 text-sm text-red-700">{error}</p>}</section>
    <section className="mt-10"><h2 className="text-xl font-bold">Repositories</h2><div className="mt-4 grid gap-4 md:grid-cols-2">{data?.repositories.map((repository) => <article key={repository.id} className="rounded-xl border border-slate-200 bg-white p-5"><div className="flex justify-between gap-3"><h3 className="font-bold">{repository.github_owner}/{repository.github_name}</h3><span className="text-sm capitalize text-slate-600">{repository.status}</span></div><p className="mt-2 text-sm text-slate-600">{repository.commit_sha ? `Pinned to ${repository.commit_sha.slice(0, 8)}` : "Preparing pinned revision"}</p>{repository.error && <p className="mt-2 text-sm text-red-700">{repository.error}</p>}{repository.status === "ready" && <Link href={`/repositories/${repository.id}`} className="mt-4 inline-block font-semibold underline">Open course</Link>}</article>) ?? <p className="text-slate-600">Import your first repository to build a course.</p>}</div></section>
  </main>;
}
