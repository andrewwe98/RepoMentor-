"use client";

import { FormEvent, useState } from "react";
import { api } from "@/lib/api";

type Message = { id?: string; role: "user" | "assistant"; content: string };

export function Tutor({ repositoryId, lessonId }: { repositoryId?: string; lessonId: string }) {
  const [threadId, setThreadId] = useState<string>(); const [messages, setMessages] = useState<Message[]>([]); const [error, setError] = useState(""); const [busy, setBusy] = useState(false);
  if (!repositoryId) return <section className="rounded-xl border border-slate-200 bg-white p-6"><h2 className="text-xl font-bold">Personal AI tutor</h2><p className="mt-2 text-slate-600">Open this lesson from its course to use the repository-grounded tutor.</p></section>;
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); const form = new FormData(event.currentTarget); const content = String(form.get("message") || "").trim(); if (!content) return;
    setBusy(true); setError(""); setMessages((current) => [...current, { role: "user", content }]); event.currentTarget.reset();
    try { const id = threadId ?? (await api<{ id: string }>("/tutor/threads", { method: "POST", body: JSON.stringify({ repository_id: repositoryId, lesson_id: lessonId }) })).id; setThreadId(id); const reply = await api<Message>(`/tutor/threads/${id}/messages`, { method: "POST", body: JSON.stringify({ content }) }); setMessages((current) => [...current, reply]); }
    catch (caught) { setError(caught instanceof Error ? caught.message : "Tutor unavailable"); }
    finally { setBusy(false); }
  }
  return <section className="rounded-xl border border-slate-200 bg-white p-6"><h2 className="text-xl font-bold">Personal AI tutor</h2><p className="mt-1 text-sm text-slate-600">Ask about this lesson or the repository. Answers should cite indexed code.</p><div className="mt-4 space-y-3">{messages.map((message, index) => <div key={`${message.role}-${index}`} className={message.role === "user" ? "ml-8 rounded-lg bg-slate-100 p-3" : "mr-8 rounded-lg bg-emerald-50 p-3"}><p className="text-xs font-bold uppercase text-slate-500">{message.role}</p><p className="mt-1 text-sm">{message.content}</p></div>)}</div><form onSubmit={submit} className="mt-4 flex gap-2"><input name="message" aria-label="Ask your tutor" className="min-w-0 flex-1 rounded-md border border-slate-300 p-2" placeholder="Ask a question about this code…" /><button disabled={busy} className="rounded-md bg-slate-900 px-4 py-2 font-semibold text-white">{busy ? "…" : "Ask"}</button></form>{error && <p className="mt-2 text-sm text-red-700">{error}</p>}</section>;
}
