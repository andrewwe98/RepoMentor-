# RepoMentor delivery plan

## Scope and decisions

RepoMentor is a learning platform for GitHub repositories. Its first release supports public repositories, a pinned commit SHA per import, English lessons, authenticated individual users, multiple-choice and short-answer quizzes, and a retrieval-grounded tutor.

Private-repository OAuth, organization workspaces, collaborative courses, billing, and automatic reprocessing on upstream changes are out of scope for the first release.

## Milestone 0 — foundation

**Goal:** establish a reproducible, typed, testable local environment.

- Create the `apps/web`, `services/api`, `services/worker`, `packages/contracts`, and `infra/docker` structure.
- Configure Next.js, TypeScript strict mode, Tailwind CSS, ESLint, and Vitest.
- Configure FastAPI, SQLAlchemy/Alembic, Pydantic settings, pytest, Celery, and Redis.
- Create Dockerfiles and Docker Compose services for web, API, worker, PostgreSQL with pgvector, and Redis.
- Add `.env.example`, health checks, formatting/lint scripts, and CI for tests and type checks.

**Exit criteria:** `docker compose up` starts all services; the web and API health endpoints respond; frontend Vitest and backend pytest suites run in CI.

## Milestone 1 — identity and dashboard shell

**Goal:** give users a secure private workspace.

- Implement registration, login, logout, password reset-ready token/session model, and protected routes.
- Use password hashing, HTTP-only secure cookies, CSRF protections where applicable, request validation, and authentication rate limits backed by Redis.
- Create dashboard navigation and empty states for repositories, courses, and activity.
- Add API endpoints for current user and dashboard summary.

**Exit criteria:** a user can register, sign in/out, cannot access protected pages unauthenticated, and sees only their own dashboard data.

## Milestone 2 — repository import pipeline

**Goal:** safely import a reproducible view of a public GitHub repository.

- Accept a normalized GitHub owner/repository URL and optional branch/tag/commit reference.
- Use the GitHub API to validate visibility and retrieve metadata; resolve the requested ref to a commit SHA.
- Queue an import job through Celery; clone/check out the commit using GitPython into an isolated temporary workspace.
- Apply limits for repository size, file count, file size, supported extensions, binary files, generated files, and excluded paths.
- Persist import/job state and show queued, running, complete, and failed states in the dashboard.

**Exit criteria:** valid public repositories import asynchronously with a pinned SHA, invalid/oversized repositories fail with a useful message, and repository code is never executed.

## Milestone 3 — code map and retrieval index

**Goal:** turn source files into navigable, cited context for generation and questions.

- Parse supported languages with Tree-sitter; initially prioritize TypeScript/JavaScript, Python, JSON/YAML, and Markdown.
- Extract files, imports, exports, classes, functions, comments/docstrings, and line ranges.
- Build a repository map with module/dependency relationships and score important entry points.
- Chunk code and documentation without splitting symbols when possible.
- Generate OpenAI embeddings and store them in pgvector with repository, commit, path, symbol, and line-range metadata.
- Add retrieval tests that confirm results are restricted to the selected repository and commit.

**Exit criteria:** an imported repository has a searchable code map and semantically relevant, traceable chunks.

## Milestone 4 — curriculum generation

**Goal:** generate a reviewable learning path that explains the codebase in manageable steps.

- Define structured schemas for course, module, lesson, learning unit, code citation, and quiz question.
- Build a LangGraph workflow: plan course → retrieve code context → draft content → validate schemas/citations → review coverage → persist.
- Generate an overview first, followed by architecture, major modules, important files/symbols, and details in prerequisite order.
- Limit lesson size and attach every technical claim to retrieved evidence or label it as an inference.
- Create course and lesson APIs plus lesson pages with code references and completion controls.

**Exit criteria:** a learner can open an imported repository and complete a coherent, cited course that drills down from architecture to small implementation details.

## Milestone 5 — quizzes and progress

**Goal:** reinforce learning and tailor what comes next.

- Generate and validate multiple-choice and short-answer quizzes for each lesson.
- Persist quiz versions, questions, options, correct answers, explanations, attempts, and scores.
- Grade deterministic question types server-side; use an LLM only for short-answer feedback with a clearly defined rubric and evidence context.
- Record lesson completion and compute course/module progress.
- Surface recent results and recommended next lessons on the dashboard.

**Exit criteria:** users can take a quiz, receive explanations, resume their course, and see accurate progress that is private to their account.

## Milestone 6 — personal AI tutor

**Goal:** provide safe, source-grounded help inside the learning flow.

- Add a tutor chat tied to the user, repository, commit, and active lesson.
- Retrieve relevant code/documentation via pgvector and pass lesson state plus quiz performance to the LangGraph tutor flow.
- Require citations with file paths and line ranges; state when the repository does not support an answer.
- Stream responses to the web app and persist conversation history subject to retention rules.
- Apply authentication, ownership checks, Redis-based rate limiting, token budgets, and abuse/error handling.

**Exit criteria:** the tutor gives contextual answers with code citations, declines unsupported claims, and cannot access another user’s material.

## Milestone 7 — hardening and release readiness

**Goal:** make the product reliable, observable, and deployable.

- Add structured logging, error tracking hooks, job metrics, latency metrics, and correlation IDs across web/API/workers.
- Add retries with idempotency keys for Celery tasks and clear failure recovery/re-index flows.
- Document database backups, migration process, secrets management, and retention/deletion behavior.
- Load test imports and tutor requests; set concurrency and cost safeguards.
- Complete accessibility, responsive design, security review, and end-to-end smoke tests.

**Exit criteria:** production configuration is documented, critical paths are monitored, and release checks pass in a clean Docker environment.

## Initial data model

| Entity | Key fields |
| --- | --- |
| `users` | id, email, password_hash, created_at |
| `sessions` | id, user_id, token_hash, expires_at |
| `repositories` | id, user_id, github_owner, github_name, default_branch, selected_ref, commit_sha, status |
| `repository_files` | repository_id, commit_sha, path, language, content_hash, size_bytes |
| `code_symbols` | repository_id, commit_sha, file_id, kind, name, start_line, end_line |
| `code_chunks` | repository_id, commit_sha, file_id, symbol_id, content, embedding, metadata |
| `courses` | id, repository_id, commit_sha, title, status, version |
| `modules` | course_id, position, title, summary |
| `lessons` | module_id, position, title, content, estimated_minutes |
| `lesson_citations` | lesson_id, file_id, symbol_id, start_line, end_line |
| `lesson_progress` | user_id, lesson_id, status, completed_at |
| `quizzes` | lesson_id, version, status |
| `quiz_questions` | quiz_id, position, type, prompt, answer_spec, explanation |
| `quiz_attempts` | user_id, quiz_id, score, submitted_at |
| `tutor_threads` | user_id, repository_id, lesson_id, commit_sha |
| `tutor_messages` | thread_id, role, content, citations, created_at |
| `jobs` | repository_id, kind, state, idempotency_key, error, timestamps |

All ownership-sensitive reads and writes must enforce `user_id` at the service layer. Embeddings and generated content must be scoped by both `repository_id` and `commit_sha`.

## API boundary (initial)

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/auth/register` | Create an account |
| `POST` | `/auth/login` | Start a session |
| `POST` | `/auth/logout` | End the current session |
| `GET` | `/me` | Return authenticated user |
| `GET` | `/dashboard` | Return summary and recommendations |
| `POST` | `/repositories` | Start a repository import |
| `GET` | `/repositories/{id}` | Return metadata and processing state |
| `POST` | `/repositories/{id}/reindex` | Queue a new analysis for the pinned/refreshed revision |
| `GET` | `/courses/{id}` | Return course structure and progress |
| `GET` | `/lessons/{id}` | Return lesson content and citations |
| `POST` | `/lessons/{id}/complete` | Mark completion |
| `GET` | `/lessons/{id}/quiz` | Return the active quiz |
| `POST` | `/quizzes/{id}/attempts` | Submit answers and return feedback |
| `POST` | `/tutor/threads` | Create or resume a scoped tutor conversation |
| `POST` | `/tutor/threads/{id}/messages` | Stream a grounded tutor response |

## Test strategy

| Layer | Tooling | Required coverage |
| --- | --- | --- |
| Next.js unit/component | Vitest + Testing Library | auth forms, dashboard states, lesson/quiz UI, tutor citations |
| Next.js integration | Vitest with API mocks | route guards, error states, streaming tutor UI |
| FastAPI unit/integration | pytest + test database/Redis | auth, authorization, API schemas, progress, quiz grading |
| Workers | pytest with mocked GitHub/OpenAI | idempotency, input limits, parsing, retries, job state transitions |
| LangGraph | pytest fixtures/golden outputs | schema validation, citations, unsupported-answer handling |
| End-to-end | browser test runner selected during implementation | registration → import → lesson → quiz → tutor happy path |

Tests must not call live GitHub or OpenAI services by default. Use recorded fixtures or fakes, and run any live integration checks only as an explicit, gated environment.

## Key risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Untrusted repository content | Never execute imported code; isolate clone workspaces; enforce size/time/path limits. |
| Hallucinated lessons or tutor claims | Require retrieval and code citations; validate structured output; label inferences. |
| Cross-user data exposure | Enforce ownership at every endpoint and scope retrieval by repository and commit. |
| Cost/latency of generation | Use asynchronous jobs, cache reusable artifacts, cap contexts, and impose per-user quotas. |
| Stale course content | Pin courses to commit SHA and make re-indexing a deliberate new version. |

## Build order

Implement milestones in order. Do not start AI lesson generation before the repository import, code map, commit scoping, and retrieval citation model are working. Do not expose the tutor before authentication, retrieval isolation, and rate limits are in place.
