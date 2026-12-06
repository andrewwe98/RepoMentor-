from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Response, status
from fastapi.middleware.cors import CORSMiddleware
from openai import OpenAI
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from .config import get_settings
from .database import Base, engine, get_db
from .models import CodeChunk, Course, Lesson, LessonProgress, Module, Quiz, QuizAttempt, Repository, RepositoryStatus, TutorMessage, TutorThread, User
from .repository import parse_github_url
from .schemas import (CourseOut, LessonOut, ModuleOut, QuizOut, QuizResult, QuizSubmission,
                      RepositoryCreate, RepositoryOut, TutorMessageCreate, TutorMessageOut,
                      TutorThreadCreate, UserCredentials, UserOut)
from .security import COOKIE_NAME, create_session_token, get_current_user, hash_password, verify_password


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.database_url.startswith("postgresql"):
        with engine.begin() as connection:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="RepoMentor API", version="0.1.0", lifespan=lifespan)
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.web_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def set_session(response: Response, user: User) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=create_session_token(user),
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.session_hours * 3600,
        path="/",
    )


def owned_repository(repository_id: str, user: User, db: Session) -> Repository:
    repository = db.scalar(select(Repository).where(Repository.id == repository_id, Repository.user_id == user.id))
    if not repository:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")
    return repository


def owned_lesson(lesson_id: str, user: User, db: Session) -> Lesson:
    lesson = db.scalar(
        select(Lesson)
        .join(Module, Lesson.module_id == Module.id)
        .join(Course, Module.course_id == Course.id)
        .join(Repository, Course.repository_id == Repository.id)
        .where(Lesson.id == lesson_id, Repository.user_id == user.id)
    )
    if not lesson:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found")
    return lesson


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/auth/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(credentials: UserCredentials, response: Response, db: Session = Depends(get_db)) -> User:
    email = credentials.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account already exists for this email")
    user = User(email=email, password_hash=hash_password(credentials.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    set_session(response, user)
    return user


@app.post("/auth/login", response_model=UserOut)
def login(credentials: UserCredentials, response: Response, db: Session = Depends(get_db)) -> User:
    user = db.scalar(select(User).where(User.email == credentials.email.lower()))
    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    set_session(response, user)
    return user


@app.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> Response:
    response.delete_cookie(COOKIE_NAME, path="/")
    return response


@app.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> User:
    return user


@app.get("/dashboard")
def dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    repositories = list(db.scalars(select(Repository).where(Repository.user_id == user.id).order_by(Repository.updated_at.desc())))
    completed = db.scalar(select(func.count()).select_from(LessonProgress).where(LessonProgress.user_id == user.id)) or 0
    return {"repositories": [RepositoryOut.model_validate(repository).model_dump(mode="json") for repository in repositories], "completed_lessons": completed}


@app.post("/repositories", response_model=RepositoryOut, status_code=status.HTTP_202_ACCEPTED)
def create_repository(payload: RepositoryCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Repository:
    owner, name = parse_github_url(str(payload.url))
    existing = db.scalar(select(Repository).where(Repository.user_id == user.id, Repository.github_owner == owner, Repository.github_name == name, Repository.selected_ref == payload.ref))
    if existing:
        return existing
    repository = Repository(user_id=user.id, github_owner=owner, github_name=name, selected_ref=payload.ref, status=RepositoryStatus.queued.value)
    db.add(repository)
    db.commit()
    db.refresh(repository)
    from .worker import import_repository
    import_repository.delay(repository.id)
    return repository


@app.get("/repositories/{repository_id}", response_model=RepositoryOut)
def get_repository(repository_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Repository:
    return owned_repository(repository_id, user, db)


@app.get("/repositories/{repository_id}/course", response_model=CourseOut)
def get_repository_course(repository_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> CourseOut:
    owned_repository(repository_id, user, db)
    course = db.scalar(select(Course).where(Course.repository_id == repository_id))
    if not course:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Course is still being prepared")
    return get_course(course.id, user, db)


@app.post("/repositories/{repository_id}/reindex", response_model=RepositoryOut, status_code=status.HTTP_202_ACCEPTED)
def reindex_repository(repository_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Repository:
    repository = owned_repository(repository_id, user, db)
    repository.status, repository.error = RepositoryStatus.queued.value, None
    db.commit()
    from .worker import import_repository
    import_repository.delay(repository.id)
    db.refresh(repository)
    return repository


@app.get("/courses/{course_id}", response_model=CourseOut)
def get_course(course_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> CourseOut:
    course = db.scalar(select(Course).join(Repository).where(Course.id == course_id, Repository.user_id == user.id))
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    modules = list(db.scalars(select(Module).where(Module.course_id == course.id).order_by(Module.position)))
    module_out = []
    lesson_ids = []
    for module in modules:
        lessons = list(db.scalars(select(Lesson).where(Lesson.module_id == module.id).order_by(Lesson.position)))
        lesson_ids.extend(lesson.id for lesson in lessons)
        module_out.append(ModuleOut(id=module.id, position=module.position, title=module.title, summary=module.summary, lessons=[LessonOut.model_validate(lesson) for lesson in lessons]))
    completed = 0 if not lesson_ids else db.scalar(select(func.count()).select_from(LessonProgress).where(LessonProgress.user_id == user.id, LessonProgress.lesson_id.in_(lesson_ids))) or 0
    return CourseOut(id=course.id, title=course.title, summary=course.summary, modules=module_out, completed_lessons=completed, total_lessons=len(lesson_ids))


@app.get("/lessons/{lesson_id}", response_model=LessonOut)
def get_lesson(lesson_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Lesson:
    return owned_lesson(lesson_id, user, db)


@app.post("/lessons/{lesson_id}/complete", status_code=status.HTTP_204_NO_CONTENT)
def complete_lesson(lesson_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Response:
    owned_lesson(lesson_id, user, db)
    if not db.get(LessonProgress, {"user_id": user.id, "lesson_id": lesson_id}):
        db.add(LessonProgress(user_id=user.id, lesson_id=lesson_id))
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/lessons/{lesson_id}/quiz", response_model=QuizOut)
def get_quiz(lesson_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Quiz:
    owned_lesson(lesson_id, user, db)
    quiz = db.scalar(select(Quiz).where(Quiz.lesson_id == lesson_id))
    if not quiz:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not ready")
    public_questions = [{key: value for key, value in question.items() if key != "answer"} for question in quiz.questions]
    return QuizOut(id=quiz.id, lesson_id=quiz.lesson_id, questions=public_questions)


@app.post("/quizzes/{quiz_id}/attempts", response_model=QuizResult)
def submit_quiz(quiz_id: str, payload: QuizSubmission, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> QuizResult:
    quiz = db.scalar(select(Quiz).join(Lesson).join(Module).join(Course).join(Repository).where(Quiz.id == quiz_id, Repository.user_id == user.id))
    if not quiz:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")
    answers = {answer.get("question_id"): answer.get("answer") for answer in payload.answers}
    feedback = [{"question_id": question["id"], "correct": answers.get(question["id"]) == question["answer"], "explanation": question["explanation"]} for question in quiz.questions]
    score = sum(item["correct"] for item in feedback)
    db.add(QuizAttempt(user_id=user.id, quiz_id=quiz.id, score=score, answers=payload.answers))
    db.commit()
    return QuizResult(score=score, total=len(quiz.questions), feedback=feedback)


@app.post("/tutor/threads")
def create_tutor_thread(payload: TutorThreadCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    owned_repository(payload.repository_id, user, db)
    if payload.lesson_id:
        owned_lesson(payload.lesson_id, user, db)
    thread = TutorThread(user_id=user.id, repository_id=payload.repository_id, lesson_id=payload.lesson_id)
    db.add(thread)
    db.commit()
    return {"id": thread.id}


@app.post("/tutor/threads/{thread_id}/messages", response_model=TutorMessageOut)
def tutor_message(thread_id: str, payload: TutorMessageCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> TutorMessage:
    thread = db.scalar(select(TutorThread).where(TutorThread.id == thread_id, TutorThread.user_id == user.id))
    if not thread:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tutor thread not found")
    db.add(TutorMessage(thread_id=thread.id, role="user", content=payload.content, citations=[]))
    chunks = list(db.scalars(select(CodeChunk).where(CodeChunk.repository_id == thread.repository_id).limit(3)))
    citations = [{"path": chunk.path, "start_line": chunk.start_line, "end_line": chunk.end_line} for chunk in chunks]
    if settings.openai_api_key and chunks:
        context = "\n\n".join(f"FILE: {chunk.path}\n{chunk.content}" for chunk in chunks)
        completion = OpenAI(api_key=settings.openai_api_key).chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are RepoMentor's tutor. Answer only from the supplied repository excerpts. If evidence is insufficient, say so. Cite file paths and line ranges in plain text."},
                {"role": "user", "content": f"Question: {payload.content}\n\nRepository excerpts:\n{context}"},
            ],
        )
        answer = completion.choices[0].message.content or "I could not produce an answer from the indexed repository context."
    elif chunks:
        answer = f"I found relevant indexed context in {', '.join(chunk.path for chunk in chunks)}. Configure OPENAI_API_KEY to enable a generated, source-grounded explanation; the cited files are available below."
    else:
        answer = "This repository has not finished indexing yet, so I cannot ground an answer in its source code."
    response = TutorMessage(thread_id=thread.id, role="assistant", content=answer, citations=citations)
    db.add(response)
    db.commit()
    db.refresh(response)
    return response
