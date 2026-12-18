import re
from datetime import datetime, timedelta, timezone

from . import storage

PRIORITIES = ("low", "normal", "high")
SORT_KEYS = ("id", "created", "text", "due", "priority")
TAG_RE = re.compile(r"#(\w+)")


class TaskError(Exception):
    pass


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _extract_tags(text: str):
    tags = [m.group(1).lower() for m in TAG_RE.finditer(text)]
    clean = TAG_RE.sub("", text)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean, tags


def _validate_priority(p: str) -> str:
    if p not in PRIORITIES:
        raise TaskError(f"Неверный приоритет: {p}. Допустимо: {', '.join(PRIORITIES)}.")
    return p


def _validate_due(due: str) -> str:
    try:
        datetime.strptime(due, "%Y-%m-%d")
    except (ValueError, TypeError):
        raise TaskError(f"Неверный формат даты: {due}. Ожидается YYYY-MM-DD.")
    return due


def _parse_due(due: str):
    return datetime.strptime(due, "%Y-%m-%d").date()


def _normalize_task(t: dict) -> dict:
    t.setdefault("priority", "normal")
    t.setdefault("tags", [])
    t.setdefault("due", None)
    return t


def add_task(text: str, priority: str = "normal", due=None, path=None) -> dict:
    text = text.strip()
    if not text:
        raise TaskError("Текст задачи не может быть пустым.")
    priority = _validate_priority(priority)
    if due is not None:
        due = _validate_due(due)
    clean_text, tags = _extract_tags(text)
    if not clean_text:
        raise TaskError("Текст задачи не может состоять только из тегов.")
    data = storage.load_data(path)
    task = {
        "id": data["next_id"],
        "text": clean_text,
        "done": False,
        "created_at": _now_iso(),
        "priority": priority,
        "tags": tags,
        "due": due,
    }
    data["tasks"].append(task)
    data["next_id"] += 1
    storage.save_data(data, path)
    return task


def query_tasks(
    path=None,
    *,
    text_contains=None,
    open_only=False,
    done_only=False,
    tag=None,
    priority=None,
    due=None,
    sort_by="id",
):
    tasks = [_normalize_task(t) for t in storage.load_data(path)["tasks"]]
    if text_contains is not None:
        q = text_contains.lower()
        tasks = [t for t in tasks if q in t.get("text", "").lower()]
    if open_only:
        tasks = [t for t in tasks if not t.get("done")]
    elif done_only:
        tasks = [t for t in tasks if t.get("done")]
    if tag:
        tag_l = tag.lower()
        tasks = [t for t in tasks if tag_l in [x.lower() for x in t.get("tags", [])]]
    if priority:
        tasks = [t for t in tasks if t.get("priority", "normal") == priority]
    if due:
        today = datetime.now().date()
        if due == "overdue":
            tasks = [t for t in tasks if t.get("due") and _parse_due(t["due"]) < today]
        elif due == "today":
            tasks = [t for t in tasks if t.get("due") and _parse_due(t["due"]) == today]
        elif due == "week":
            week_end = today + timedelta(days=7)
            tasks = [t for t in tasks if t.get("due") and _parse_due(t["due"]) <= week_end]
        else:
            raise TaskError(f"Неизвестный фильтр дедлайна: {due}")
    if sort_by == "id":
        tasks = sorted(tasks, key=lambda t: t.get("id", 0))
    elif sort_by == "created":
        tasks = sorted(tasks, key=lambda t: t.get("created_at", ""))
    elif sort_by == "text":
        tasks = sorted(tasks, key=lambda t: t.get("text", "").lower())
    elif sort_by == "due":
        tasks = sorted(tasks, key=lambda t: (t.get("due") is None, t.get("due") or "9999-99-99"))
    elif sort_by == "priority":
        order = {"high": 0, "normal": 1, "low": 2}
        tasks = sorted(tasks, key=lambda t: order.get(t.get("priority", "normal"), 1))
    else:
        raise TaskError(f"Неизвестная сортировка: {sort_by}")
    return tasks


def list_tasks(path=None):
    return query_tasks(path)


def find_tasks(query: str, path=None):
    query = query.strip()
    if not query:
        raise TaskError("Поисковый запрос не может быть пустым.")
    return query_tasks(path, text_contains=query)


def _find_task(data: dict, task_id: int) -> dict:
    for t in data["tasks"]:
        if t.get("id") == task_id:
            return _normalize_task(t)
    raise TaskError(f"Задача #{task_id} не найдена.")


def edit_task(task_id: int, text=None, priority=None, due="__unset__", path=None) -> dict:
    data = storage.load_data(path)
    task = _find_task(data, task_id)
    changed = False
    if text is not None:
        clean, tags = _extract_tags(text.strip())
        if not clean:
            raise TaskError("Текст задачи не может быть пустым.")
        task["text"] = clean
        task["tags"] = tags
        changed = True
    if priority is not None:
        task["priority"] = _validate_priority(priority)
        changed = True
    if due != "__unset__":
        if due == "" or due is None:
            task["due"] = None
        else:
            task["due"] = _validate_due(due)
        changed = True
    if not changed:
        raise TaskError("Нечего менять. Укажите текст, --priority или --due.")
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
