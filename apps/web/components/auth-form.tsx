"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    const data = new FormData(event.currentTarget);
    try {
      await api(`/auth/${mode}`, { method: "POST", body: JSON.stringify({ email: data.get("email"), password: data.get("password") }) });
      router.push("/dashboard"); router.refresh();
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Unable to continue"); }
    finally { setBusy(false); }
  }
  return <form onSubmit={submit} className="mt-7 space-y-4">
    <label className="block text-sm font-medium">Email<input required name="email" type="email" className="mt-1 w-full rounded-md border border-slate-300 p-3" /></label>
    <label className="block text-sm font-medium">Password<input required name="password" minLength={12} type="password" className="mt-1 w-full rounded-md border border-slate-300 p-3" /></label>
    {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
    <button disabled={busy} className="w-full rounded-md bg-slate-900 p-3 font-semibold text-white disabled:opacity-50">{busy ? "Working…" : mode === "login" ? "Sign in" : "Create account"}</button>
  </form>;
}
