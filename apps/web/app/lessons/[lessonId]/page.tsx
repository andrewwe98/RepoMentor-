"use client";

import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api, Lesson } from "@/lib/api";
import { Quiz } from "@/components/quiz";
import { Tutor } from "@/components/tutor";

export default function LessonPage() {
  const { lessonId } = useParams<{ lessonId: string }>(); const searchParams = useSearchParams(); const [lesson, setLesson] = useState<Lesson>(); const [error, setError] = useState(""); const [complete, setComplete] = useState(false);
  useEffect(() => { api<Lesson>(`/lessons/${lessonId}`).then(setLesson).catch((caught: Error) => setError(caught.message)); }, [lessonId]);
  async function markComplete() { await api<void>(`/lessons/${lessonId}/complete`, { method: "POST" }); setComplete(true); }
  if (error) return <main className="mx-auto max-w-3xl px-6 py-14"><p className="text-red-700">{error}</p><Link className="mt-5 inline-block underline" href="/dashboard">Dashboard</Link></main>;
  if (!lesson) return <main className="mx-auto max-w-3xl px-6 py-14">Loading lesson…</main>;
  return <main className="mx-auto max-w-3xl px-6 py-12"><p className="font-semibold text-emerald-700">{lesson.estimated_minutes} MINUTE LESSON</p><h1 className="mt-1 text-4xl font-bold">{lesson.title}</h1><article className="mt-8 rounded-xl border border-slate-200 bg-white p-7 text-lg leading-8"><p>{lesson.content}</p>{lesson.citations.files && <div className="mt-6 border-t border-slate-100 pt-4"><h2 className="text-sm font-bold uppercase tracking-wide text-slate-500">Repository references</h2><ul className="mt-2 text-sm text-slate-600">{lesson.citations.files.map((file) => <li key={file}>{file}</li>)}</ul></div>}</article><button onClick={() => void markComplete()} disabled={complete} className="mt-5 rounded-md bg-emerald-700 px-4 py-2 font-semibold text-white disabled:opacity-50">{complete ? "Lesson completed" : "Mark complete"}</button><div className="mt-8 space-y-6"><Quiz lessonId={lessonId} /><Tutor lessonId={lessonId} repositoryId={searchParams.get("repository") ?? undefined} /></div></main>;
}
