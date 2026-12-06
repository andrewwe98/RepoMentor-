import "./globals.css";
import Link from "next/link";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "RepoMentor", description: "Learn any GitHub repository, one detail at a time." };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>
    <header className="border-b border-slate-200 bg-white"><nav className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
      <Link href="/" className="text-xl font-bold tracking-tight">RepoMentor</Link>
      <div className="flex gap-4 text-sm"><Link href="/dashboard">Dashboard</Link><Link href="/login">Sign in</Link></div>
    </nav></header>
    {children}
  </body></html>;
}
