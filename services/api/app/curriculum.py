from typing import TypedDict
from collections import defaultdict

from langgraph.graph import END, START, StateGraph


class CurriculumState(TypedDict):
    repository_name: str
    commit_sha: str
    file_count: int
    entries: list[dict]
    curriculum: list[dict]


def plan_course(state: CurriculumState) -> CurriculumState:
    paths = [entry["path"] for entry in state["entries"]]
    grouped: dict[str, list[str]] = defaultdict(list)
    for path in paths:
        group = path.split("/", 1)[0] if "/" in path else "root"
        grouped[group].append(path)
    curriculum = [
        {
            "title": "Repository orientation",
            "summary": "Start with the repository's purpose, entry points, and top-level layout.",
            "lessons": [
                {"title": "Map the project", "content": f"This revision contains {state['file_count']} safely indexed files. Begin with the top-level layout, then move from entry points toward implementation details.", "files": paths[:8]},
                {"title": "Find the entry points", "content": "Use the cited root files and configuration to identify how the application, tests, and build tooling start.", "files": grouped.get("root", [])[:8]},
            ],
        }
    ]
    for group, files in list(grouped.items())[:8]:
        if group == "root":
            continue
        lessons = []
        for path in files[:5]:
            lessons.append({
                "title": f"Explore {path}",
                "content": f"Read {path} as one focused unit. Identify its public interface, inputs, outputs, dependencies, and the callers that connect it to the wider {group} area.",
                "files": [path],
            })
        if lessons:
            curriculum.append({"title": f"Inside {group}", "summary": f"Break the {group} area into small, file-level learning units.", "lessons": lessons})
    state["curriculum"] = curriculum
    return state


def validate_curriculum(state: CurriculumState) -> CurriculumState:
    if not state["curriculum"]:
        raise ValueError("Curriculum generation produced no modules")
    return state


graph = StateGraph(CurriculumState)
graph.add_node("plan", plan_course)
graph.add_node("validate", validate_curriculum)
graph.add_edge(START, "plan")
graph.add_edge("plan", "validate")
graph.add_edge("validate", END)
curriculum_graph = graph.compile()
