import Link from "next/link";
import { AuthForm } from "@/components/auth-form";
export default function RegisterPage() { return <main className="mx-auto max-w-md px-6 py-16"><h1 className="text-3xl font-bold">Start learning codebases</h1><p className="mt-2 text-slate-600">Use at least 12 characters for your password.</p><AuthForm mode="register" /><p className="mt-5 text-sm">Already have an account? <Link className="underline" href="/login">Sign in</Link>.</p></main>; }
