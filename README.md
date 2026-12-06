# RepoMentor

RepoMentor turns a GitHub repository into a guided learning experience. It analyzes a codebase, breaks it into approachable lessons, tests understanding with quizzes, and gives each learner a context-aware AI tutor.

## Product goals

- Let a learner securely connect a public GitHub repository and understand it without reading everything at once.
- Create a learning path that starts with architecture and narrows into files, symbols, dependencies, and implementation details.
- Make progress measurable through lessons, quizzes, and a personalized dashboard.
- Keep tutor responses grounded in the selected repository and its indexed source code.

## Core experience

1. A user registers or signs in.
2. From the dashboard, they import a repository by GitHub URL.
3. RepoMentor fetches the selected revision, parses the source tree, and builds an embedding index.
4. The system generates a course: repository overview, architecture, modules, important files, and small concept-level lessons.
5. The learner works through lessons, asks the AI tutor repository-specific questions, and completes quizzes.
6. The dashboard tracks completed lessons, quiz results, and recommended next steps.

## Features

### Authentication and accounts

- Email/password registration and login with secure, HTTP-only sessions.
- Password hashing, validation, rate limiting, and protected application routes.
- User-owned repositories, courses, lesson progress, tutor conversations, and quiz attempts.

### Dashboard

- Repository import and processing status.
- Course progress, recent activity, quiz performance, and suggested next lesson.
- Repository management, including revision metadata and re-index controls.

### Repository ingestion and analysis

- GitHub API validation and metadata retrieval.
- GitPython cloning/checkouts to a pinned commit SHA.
- File filtering and language detection.
- Tree-sitter parsing to extract imports, symbols, comments, and structural relationships.
- LangGraph workflow to coordinate analysis, lesson drafting, review, and quiz generation.
- OpenAI embeddings stored in PostgreSQL with pgvector for retrieval-augmented generation (RAG).

### Lessons, quizzes, and tutor

- A progressive course hierarchy: course → module → lesson → small learning unit.
- Lessons include purpose, code references, explanations, prerequisites, and checkpoints.
- Quizzes support multiple choice and short-answer questions with explanations.
- The AI tutor cites relevant repository files/symbols and adapts to the learner's current lesson and past results.

## Tech stack

| Area | Technology |
| --- | --- |
| Web app | Next.js, TypeScript, Tailwind CSS |
| API and workers | Python, FastAPI, Celery |
| Agent orchestration | LangGraph |
| Code analysis | Tree-sitter, GitPython, GitHub API |
| AI | OpenAI API |
| Data | PostgreSQL, pgvector, Redis |
| Containers | Docker and Docker Compose |
| Tests | Vitest (frontend); pytest is recommended for the FastAPI service |

## Proposed architecture

```text
Next.js web app
  ├─ authentication, dashboard, lessons, quizzes, tutor UI
  └─ FastAPI service
       ├─ PostgreSQL + pgvector: users, courses, progress, embeddings
       ├─ Redis: cache, rate limits, Celery broker/result backend
       └─ Celery workers
            ├─ GitHub API + GitPython: import a pinned repository revision
            ├─ Tree-sitter: parse and map code structure
            └─ LangGraph + OpenAI: generate/review lessons and answer tutor questions
```

## Repository layout

```text
apps/
  web/                 # Next.js application
services/
  api/                 # FastAPI application and LangGraph workflows
  worker/              # Celery tasks for ingestion and generation
packages/
  contracts/           # Shared API schemas/types (generated or maintained)
infra/
  docker/              # Dockerfiles and local container configuration
docs/                  # Architecture and product decisions
PLAN.md                # Delivery plan and milestones
```

## Development principles

- Pin every imported repository to a commit SHA so lessons and citations are reproducible.
- Treat cloned repositories as untrusted input: do not execute repository code during ingestion.
- Enforce repository size, file count, and processing-time limits before cloning/parsing.
- Use structured outputs and validation for AI-generated lessons and quizzes.
- Store source snippets and embeddings with path, symbol, commit SHA, and byte/line ranges for traceable tutor answers.
- Keep secrets in environment variables; never expose GitHub or OpenAI credentials to the browser.
- Dockerize every service for consistent local development and deployment.

## Run locally

1. Copy `.env.example` to `.env` and set a strong `SESSION_SECRET`. Add `OPENAI_API_KEY` and `GITHUB_TOKEN` to enable their integrations.
2. Start the stack with `docker compose up --build`.
3. Open `http://localhost:3000`, create an account, and import a public GitHub repository.

For local browser HTTP, keep `COOKIE_SECURE=false`. Production deployments must use HTTPS and set it to `true`.

### Run without Docker

For a frontend/API demo without PostgreSQL or Redis, use SQLite and eager Celery tasks:

```bash
cd services/api
DATABASE_URL=sqlite:////private/tmp/repomentor-dev.db CELERY_EAGER=true WEB_ORIGIN=http://127.0.0.1:3000 \
  .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

cd ../../apps/web
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000 npm run dev -- --hostname 127.0.0.1 --port 3000
```

This mode is for local development only; the Docker stack remains the supported PostgreSQL, pgvector, and Redis configuration.

### Checks

- Frontend: `cd apps/web && npm install && npm test && npm run build`
- API: `cd services/api && python -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/pytest -q`

## Delivery plan

See [PLAN.md](PLAN.md) for milestones, acceptance criteria, data model, API boundaries, and test strategy.

## Status

Runnable MVP scaffold. The repository ingestion worker creates a safe file index and an initial course; configure OpenAI to enable generated, repository-grounded tutor replies.
