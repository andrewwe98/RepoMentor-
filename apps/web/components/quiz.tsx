"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type Question = { id: string; prompt: string; options: string[] };
type Quiz = { id: string; lesson_id: string; questions: Question[] };
type Result = { score: number; total: number; feedback: { question_id: string; correct: boolean; explanation: string }[] };

export function Quiz({ lessonId }: { lessonId: string }) {
  const [quiz, setQuiz] = useState<Quiz>(); const [answers, setAnswers] = useState<Record<string, string>>({}); const [result, setResult] = useState<Result>();
  useEffect(() => { api<Quiz>(`/lessons/${lessonId}/quiz`).then(setQuiz).catch(() => undefined); }, [lessonId]);
  if (!quiz) return null;
  async function submit(currentQuiz: Quiz) { setResult(await api<Result>(`/quizzes/${currentQuiz.id}/attempts`, { method: "POST", body: JSON.stringify({ answers: Object.entries(answers).map(([question_id, answer]) => ({ question_id, answer })) }) })); }
  return <section className="rounded-xl border border-slate-200 bg-white p-6"><h2 className="text-xl font-bold">Quick check</h2><div className="mt-5 space-y-6">{quiz.questions.map((question) => <fieldset key={question.id}><legend className="font-medium">{question.prompt}</legend><div className="mt-3 space-y-2">{question.options.map((option) => <label key={option} className="flex gap-2 text-sm"><input type="radio" name={question.id} value={option} onChange={() => setAnswers({ ...answers, [question.id]: option })} />{option}</label>)}</div>{result && <p className={result.feedback.find((item) => item.question_id === question.id)?.correct ? "mt-2 text-sm text-emerald-700" : "mt-2 text-sm text-red-700"}>{result.feedback.find((item) => item.question_id === question.id)?.explanation}</p>}</fieldset>)}</div><button onClick={() => void submit(quiz)} className="mt-6 rounded-md bg-slate-900 px-4 py-2 font-semibold text-white">Check answers</button>{result && <p className="mt-3 font-semibold">Score: {result.score}/{result.total}</p>}</section>;
}
