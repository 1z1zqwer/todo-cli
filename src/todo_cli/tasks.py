"""Бизнес-логика работы с задачами."""

from datetime import datetime, timezone

from . import storage


class TaskError(Exception):
    """Ошибка операции над задачей."""


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def add_task(text: str, path=None) -> dict:
    text = text.strip()
    if not text:
        raise TaskError("Текст задачи не может быть пустым.")

    data = storage.load_data(path)
    task = {
        "id": data["next_id"],
        "text": text,
        "done": False,
        "created_at": _now_iso(),
    }
    data["tasks"].append(task)
    data["next_id"] += 1
    storage.save_data(data, path)
    return task


def list_tasks(path=None):
    return storage.load_data(path)["tasks"]


def find_tasks(query: str, path=None):
    query = query.strip().lower()
    if not query:
        raise TaskError("Поисковый запрос не может быть пустым.")
    return [
        t for t in storage.load_data(path)["tasks"]
        if query in t.get("text", "").lower()
    ]


def _find_task(data: dict, task_id: int) -> dict:
    for t in data["tasks"]:
        if t.get("id") == task_id:
            return t
    raise TaskError(f"Задача #{task_id} не найдена.")


def edit_task(task_id: int, text: str, path=None) -> dict:
    text = text.strip()
    if not text:
        raise TaskError("Текст задачи не может быть пустым.")
    data = storage.load_data(path)
    task = _find_task(data, task_id)
    task["text"] = text
    storage.save_data(data, path)
    return task


def done_task(task_id: int, path=None) -> dict:
    data = storage.load_data(path)
    task = _find_task(data, task_id)
    if task.get("done"):
        raise TaskError(f"Задача #{task_id} уже выполнена.")
    task["done"] = True
    storage.save_data(data, path)
    return task


def rm_task(task_id: int, path=None) -> dict:
    data = storage.load_data(path)
    task = _find_task(data, task_id)
    data["tasks"] = [t for t in data["tasks"] if t.get("id") != task_id]
    if not data["tasks"]:
        data["next_id"] = 1
    storage.save_data(data, path)
    return task


def clear_done(path=None) -> int:
    data = storage.load_data(path)
    before = len(data["tasks"])
    data["tasks"] = [t for t in data["tasks"] if not t.get("done")]
    removed = before - len(data["tasks"])
    if not data["tasks"]:
        data["next_id"] = 1
    storage.save_data(data, path)
    return removed
