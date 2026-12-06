import shutil
import tempfile
from pathlib import Path

from celery import Celery
from git import Repo
from github import Github
from sqlalchemy import select

from .config import get_settings
from .curriculum import curriculum_graph
from .database import SessionLocal
from .models import CodeChunk, Course, Lesson, Module, Quiz, Repository, RepositoryStatus

settings = get_settings()
celery_app = Celery("repomentor", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.task_serializer = "json"
celery_app.conf.result_serializer = "json"
celery_app.conf.accept_content = ["json"]
celery_app.conf.task_always_eager = settings.celery_eager

MAX_FILES = 3_000
MAX_FILE_BYTES = 1_000_000
EXCLUDED_PARTS = {".git", "node_modules", ".venv", "vendor", "dist", "build", "coverage"}


def safe_entries(repository_path: Path) -> list[dict]:
    entries: list[dict] = []
    for path in repository_path.rglob("*"):
        if len(entries) >= MAX_FILES:
            break
        if not path.is_file() or EXCLUDED_PARTS.intersection(path.parts):
            continue
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if size <= MAX_FILE_BYTES:
            entries.append({"path": str(path.relative_to(repository_path)), "size": size})
    return entries


def store_chunks(db, repository: Repository, root: Path, entries: list[dict]) -> None:
    for entry in entries[:200]:
        path = root / entry["path"]
        try:
            content = path.read_text(encoding="utf-8")[:12_000]
        except (OSError, UnicodeDecodeError):
            continue
        if not content.strip():
            continue
        db.add(CodeChunk(
            repository_id=repository.id,
            commit_sha=repository.commit_sha or "",
            path=entry["path"],
            content=content,
            start_line=1,
            end_line=content.count("\n") + 1,
        ))


def create_course(db, repository: Repository, entries: list[dict]) -> None:
    if db.scalar(select(Course).where(Course.repository_id == repository.id)):
        return
    result = curriculum_graph.invoke({
        "repository_name": repository.github_name,
        "commit_sha": repository.commit_sha or "unknown",
        "file_count": len(entries),
        "entries": entries,
        "curriculum": [],
    })
    course = Course(
        repository_id=repository.id,
        title=f"Learn {repository.github_name}",
        summary=f"A guided introduction to {repository.github_name} at commit {repository.commit_sha}. {len(entries)} source files were safely indexed.",
    )
    db.add(course)
    db.flush()
    for module_position, module_data in enumerate(result["curriculum"], start=1):
        module = Module(course_id=course.id, position=module_position, title=module_data["title"], summary=module_data["summary"])
        db.add(module)
        db.flush()
        for lesson_position, lesson_data in enumerate(module_data["lessons"], start=1):
            lesson = Lesson(
                module_id=module.id,
                position=lesson_position,
                title=lesson_data["title"],
                content=lesson_data["content"],
                citations={"commit_sha": repository.commit_sha, "files": lesson_data.get("files", [])},
            )
            db.add(lesson)
            db.flush()
            db.add(Quiz(lesson_id=lesson.id, questions=[{
                "id": "purpose", "prompt": f"What is the best first step in '{lesson.title}'?",
                "options": ["Read the stated goal and cited code", "Run untrusted repository code", "Skip to unrelated files", "Delete generated files"],
                "answer": "Read the stated goal and cited code",
                "explanation": "Start with the lesson goal and cited evidence; RepoMentor never needs to execute imported source code.",
            }]))


@celery_app.task(name="repomentor.import_repository", autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 2})
def import_repository(repository_id: str) -> None:
    db = SessionLocal()
    workspace: str | None = None
    try:
        repository = db.get(Repository, repository_id)
        if not repository:
            return
        repository.status, repository.error = RepositoryStatus.processing.value, None
        db.commit()
        workspace = tempfile.mkdtemp(prefix="repomentor-")
        clone_url = f"https://github.com/{repository.github_owner}/{repository.github_name}.git"
        if settings.github_token:
            remote = Github(settings.github_token).get_repo(f"{repository.github_owner}/{repository.github_name}")
            if remote.private:
                raise ValueError("Private repositories are not supported")
        clone = Repo.clone_from(clone_url, workspace, depth=1, no_single_branch=bool(repository.selected_ref))
        if repository.selected_ref:
            clone.git.checkout(repository.selected_ref)
        repository.commit_sha = clone.head.commit.hexsha
        entries = safe_entries(Path(workspace))
        store_chunks(db, repository, Path(workspace), entries)
        create_course(db, repository, entries)
        repository.status = RepositoryStatus.ready.value
        db.commit()
    except Exception as exc:
        db.rollback()
        repository = db.get(Repository, repository_id)
        if repository:
            repository.status = RepositoryStatus.failed.value
            repository.error = "Import failed. Check the GitHub URL and try again."
            db.commit()
        raise exc
    finally:
        if workspace:
            shutil.rmtree(workspace, ignore_errors=True)
        db.close()
