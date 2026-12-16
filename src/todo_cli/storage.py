"""Хранение данных: чтение/запись JSON-файла с атомарной записью."""

import json
import os
import tempfile
from pathlib import Path

DEFAULT_DATA_DIR = Path.home() / ".local" / "share" / "todo"
DEFAULT_DATA_FILE = DEFAULT_DATA_DIR / "tasks.json"


class StorageError(Exception):
    """Ошибка работы с файлом данных."""


def get_data_path() -> Path:
    """Путь к файлу данных. Переопределяется через TODO_DATA_FILE."""
    env = os.environ.get("TODO_DATA_FILE")
    if env:
        return Path(env).expanduser()
    return DEFAULT_DATA_FILE


def _empty_data() -> dict:
    return {"next_id": 1, "tasks": []}


def load_data(path: Path = None) -> dict:
    if path is None:
        path = get_data_path()

    if not path.exists():
        return _empty_data()

    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        raise StorageError(f"Не удалось прочитать файл данных {path}: {e}") from e

    if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
        raise StorageError(f"Некорректный формат файла данных: {path}")

    if "next_id" not in data:
        max_id = max((t.get("id", 0) for t in data["tasks"]), default=0)
        data["next_id"] = max_id + 1

    return data


def save_data(data: dict, path: Path = None) -> None:
    if path is None:
        path = get_data_path()

    path.parent.mkdir(parents=True, exist_ok=True)

    fd, tmp_path = tempfile.mkstemp(
        dir=str(path.parent), prefix=".tasks-", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    except Exception:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
