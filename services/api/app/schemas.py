from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, HttpUrl


class UserCredentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=72)


class UserOut(BaseModel):
    id: str
    email: EmailStr


class RepositoryCreate(BaseModel):
    url: HttpUrl
    ref: str | None = Field(default=None, max_length=255)


class RepositoryOut(BaseModel):
    id: str
    github_owner: str
    github_name: str
    selected_ref: str | None
    commit_sha: str | None
    status: str
    error: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class LessonOut(BaseModel):
    id: str
    position: int
    title: str
    content: str
    estimated_minutes: int
    citations: dict

    model_config = {"from_attributes": True}


class ModuleOut(BaseModel):
    id: str
    position: int
    title: str
    summary: str
    lessons: list[LessonOut]


class CourseOut(BaseModel):
    id: str
    title: str
    summary: str
    modules: list[ModuleOut]
    completed_lessons: int
    total_lessons: int


class QuizOut(BaseModel):
    id: str
    lesson_id: str
    questions: list[dict]


class QuizSubmission(BaseModel):
    answers: list[dict]


class QuizResult(BaseModel):
    score: int
    total: int
    feedback: list[dict]


class TutorThreadCreate(BaseModel):
    repository_id: str
    lesson_id: str | None = None


class TutorMessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


class TutorMessageOut(BaseModel):
    id: str
    role: str
    content: str
    citations: list[dict]
