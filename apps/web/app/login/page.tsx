import Link from "next/link";
import { AuthForm } from "@/components/auth-form";
export default function LoginPage() { return <main className="mx-auto max-w-md px-6 py-16"><h1 className="text-3xl font-bold">Welcome back</h1><p className="mt-2 text-slate-600">Sign in to continue learning.</p><AuthForm mode="login" /><p className="mt-5 text-sm">New here? <Link className="underline" href="/register">Create an account</Link>.</p></main>; }
