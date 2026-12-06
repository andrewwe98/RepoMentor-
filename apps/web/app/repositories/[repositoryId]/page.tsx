"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api, Course } from "@/lib/api";

export default function RepositoryCoursePage() {
  const { repositoryId } = useParams<{ repositoryId: string }>();
  const [course, setCourse] = useState<Course>(); const [error, setError] = useState("");
  useEffect(() => { api<Course>(`/repositories/${repositoryId}/course`).then(setCourse).catch((caught: Error) => setError(caught.message)); }, [repositoryId]);
  if (error) return <main className="mx-auto max-w-4xl px-6 py-14"><h1 className="text-3xl font-bold">Course unavailable</h1><p className="mt-3 text-slate-600">{error}</p><Link className="mt-6 inline-block underline" href="/dashboard">Back to dashboard</Link></main>;
  if (!course) return <main className="mx-auto max-w-4xl px-6 py-14">Loading your course…</main>;
  return <main className="mx-auto max-w-4xl px-6 py-12"><p className="font-semibold text-emerald-700">GUIDED COURSE</p><h1 className="mt-1 text-4xl font-bold">{course.title}</h1><p className="mt-3 max-w-2xl text-slate-600">{course.summary}</p><p className="mt-4 text-sm font-semibold">{course.completed_lessons} of {course.total_lessons} lessons completed</p><div className="mt-10 space-y-5">{course.modules.map((module) => <section key={module.id} className="rounded-xl border border-slate-200 bg-white p-6"><h2 className="text-xl font-bold">{module.position}. {module.title}</h2><p className="mt-1 text-slate-600">{module.summary}</p><ol className="mt-4 divide-y divide-slate-100">{module.lessons.map((lesson) => <li key={lesson.id} className="flex items-center justify-between gap-4 py-4"><span><span className="mr-3 text-sm text-slate-500">{module.position}.{lesson.position}</span>{lesson.title}</span><Link className="rounded-md border border-slate-300 px-3 py-2 text-sm font-semibold" href={`/lessons/${lesson.id}?repository=${repositoryId}`}>Start lesson</Link></li>)}</ol></section>)}</div></main>;
}
