import Link from "next/link";

export default function Home() {
  return <main className="mx-auto max-w-6xl px-6 py-20">
    <div className="max-w-3xl"><p className="mb-5 font-semibold text-emerald-700">CODEBASE LEARNING, REIMAGINED</p>
      <h1 className="text-5xl font-bold tracking-tight sm:text-6xl">Understand any repository, one clear lesson at a time.</h1>
      <p className="mt-6 text-lg leading-8 text-slate-600">Import a public GitHub repository and RepoMentor turns its architecture, modules, and implementation details into guided lessons, quizzes, and grounded tutor help.</p>
      <div className="mt-8 flex gap-3"><Link className="rounded-lg bg-slate-900 px-5 py-3 font-semibold text-white" href="/register">Create an account</Link><Link className="rounded-lg border border-slate-300 bg-white px-5 py-3 font-semibold" href="/login">Sign in</Link></div>
    </div>
    <section className="mt-16 grid gap-5 md:grid-cols-3">
      {[['1. Import', 'Paste a public GitHub repository URL.'], ['2. Learn', 'Follow a course from architecture to code details.'], ['3. Practice', 'Use quizzes and a personal AI tutor to retain it.']].map(([title, text]) => <article key={title} className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"><h2 className="font-bold">{title}</h2><p className="mt-2 text-slate-600">{text}</p></article>)}
    </section>
  </main>;
}
