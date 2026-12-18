import io
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from todo_cli import colors, storage, tasks
from todo_cli.cli import main


def _today():
    return datetime.now().date()


def _offset(days: int) -> str:
    return (_today() + timedelta(days=days)).isoformat()


class BaseTest(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="todo-test-")
        self.data_path = Path(self.tmpdir) / "tasks.json"
        os.environ["TODO_DATA_FILE"] = str(self.data_path)
        colors.setup("never")

    def tearDown(self):
        os.environ.pop("TODO_DATA_FILE", None)
        shutil.rmtree(self.tmpdir, ignore_errors=True)
        colors.setup("never")


class TestAdd(BaseTest):
    def test_add_task(self):
        t = tasks.add_task("Купить молоко")
        self.assertEqual(t["id"], 1)
        self.assertEqual(t["text"], "Купить молоко")
        self.assertFalse(t["done"])
        self.assertEqual(t["priority"], "normal")
        self.assertEqual(t["tags"], [])
        self.assertIsNone(t["due"])

    def test_add_empty_raises(self):
        with self.assertRaises(tasks.TaskError):
            tasks.add_task("   ")

    def test_add_priority(self):
        t = tasks.add_task("a", priority="high")
        self.assertEqual(t["priority"], "high")

    def test_add_bad_priority(self):
        with self.assertRaises(tasks.TaskError):
            tasks.add_task("a", priority="urgent")

    def test_add_due(self):
        t = tasks.add_task("a", due="2026-12-31")
        self.assertEqual(t["due"], "2026-12-31")

    def test_add_bad_due(self):
        with self.assertRaises(tasks.TaskError):
            tasks.add_task("a", due="31.12.2026")

    def test_add_with_tags(self):
        t = tasks.add_task("Купить молоко #дом #срочно")
        self.assertEqual(t["text"], "Купить молоко")
        self.assertEqual(t["tags"], ["дом", "срочно"])

    def test_add_tags_only_raises(self):
        with self.assertRaises(tasks.TaskError):
            tasks.add_task("#дом #срочно")

    def test_next_id_increments(self):
        tasks.add_task("a")
        self.assertEqual(tasks.add_task("b")["id"], 2)


class TestList(BaseTest):
    def test_empty(self):
        self.assertEqual(tasks.list_tasks(), [])

    def test_lists_tasks(self):
        tasks.add_task("a")
        tasks.add_task("b")
        self.assertEqual([t["text"] for t in tasks.list_tasks()], ["a", "b"])


class TestFilters(BaseTest):
    def test_open_and_done(self):
        tasks.add_task("a")
        tasks.add_task("b")
        tasks.done_task(1)
        self.assertEqual(len(tasks.query_tasks(open_only=True)), 1)
        self.assertEqual(len(tasks.query_tasks(done_only=True)), 1)

    def test_filter_by_tag(self):
        tasks.add_task("a #дом")
        tasks.add_task("b #работа")
        res = tasks.query_tasks(tag="дом")
        self.assertEqual([t["text"] for t in res], ["a"])

    def test_filter_by_priority(self):
        tasks.add_task("a", priority="high")
        tasks.add_task("b", priority="low")
        res = tasks.query_tasks(priority="high")
        self.assertEqual([t["text"] for t in res], ["a"])

    def test_filter_overdue(self):
        tasks.add_task("a", due=_offset(-1))
        tasks.add_task("b", due=_offset(1))
        res = tasks.query_tasks(due="overdue")
        self.assertEqual([t["text"] for t in res], ["a"])

    def test_filter_today(self):
        tasks.add_task("a", due=_offset(0))
        tasks.add_task("b", due=_offset(1))
        res = tasks.query_tasks(due="today")
        self.assertEqual([t["text"] for t in res], ["a"])

    def test_filter_week(self):
        tasks.add_task("a", due=_offset(0))
        tasks.add_task("b", due=_offset(3))
        tasks.add_task("c", due=_offset(10))
        res = tasks.query_tasks(due="week")
        self.assertEqual({t["text"] for t in res}, {"a", "b"})


class TestSort(BaseTest):
    def test_sort_id(self):
        tasks.add_task("a")
        tasks.add_task("b")
        res = tasks.query_tasks(sort_by="id")
        self.assertEqual([t["id"] for t in res], [1, 2])

    def test_sort_text(self):
        tasks.add_task("zed")
        tasks.add_task("alpha")
        res = tasks.query_tasks(sort_by="text")
        self.assertEqual([t["text"] for t in res], ["alpha", "zed"])

    def test_sort_priority(self):
        tasks.add_task("a", priority="low")
        tasks.add_task("b", priority="high")
        tasks.add_task("c", priority="normal")
        res = tasks.query_tasks(sort_by="priority")
        self.assertEqual([t["text"] for t in res], ["b", "c", "a"])

    def test_sort_due(self):
        tasks.add_task("no-due")
        tasks.add_task("early", due="2027-01-01")
        tasks.add_task("late", due="2027-12-31")
        res = tasks.query_tasks(sort_by="due")
        self.assertEqual([t["text"] for t in res], ["early", "late", "no-due"])


class TestFind(BaseTest):
    def test_find_case_insensitive(self):
        tasks.add_task("Купить молоко")
        tasks.add_task("Написать README")
        tasks.add_task("Купить хлеб")
        res = tasks.find_tasks("купить")
        self.assertEqual(len(res), 2)

    def test_find_empty_query(self):
        with self.assertRaises(tasks.TaskError):
            tasks.find_tasks("   ")

    def test_find_nothing(self):
        tasks.add_task("a")
        self.assertEqual(tasks.find_tasks("zzz"), [])


class TestEdit(BaseTest):
    def test_edit_text(self):
        tasks.add_task("старый")
        t = tasks.edit_task(1, text="новый")
        self.assertEqual(t["text"], "новый")

    def test_edit_priority(self):
        tasks.add_task("a")
        t = tasks.edit_task(1, priority="high")
        self.assertEqual(t["priority"], "high")

    def test_edit_due(self):
        tasks.add_task("a")
        t = tasks.edit_task(1, due="2026-12-31")
        self.assertEqual(t["due"], "2026-12-31")

    def test_edit_remove_due(self):
        tasks.add_task("a", due="2026-12-31")
        t = tasks.edit_task(1, due="")
        self.assertIsNone(t["due"])

    def test_edit_empty_raises(self):
        tasks.add_task("a")
        with self.assertRaises(tasks.TaskError):
            tasks.edit_task(1, text="   ")

    def test_edit_nothing_raises(self):
        tasks.add_task("a")
        with self.assertRaises(tasks.TaskError):
            tasks.edit_task(1)

    def test_edit_missing(self):
        with self.assertRaises(tasks.TaskError):
            tasks.edit_task(999, text="x")

    def test_edit_tags(self):
        tasks.add_task("a")
        t = tasks.edit_task(1, text="b #работа")
        self.assertEqual(t["text"], "b")
        self.assertEqual(t["tags"], ["работа"])


class TestDone(BaseTest):
    def test_done(self):
        tasks.add_task("a")
        self.assertTrue(tasks.done_task(1)["done"])

    def test_done_missing(self):
        with self.assertRaises(tasks.TaskError):
            tasks.done_task(999)

    def test_done_already_done(self):
        tasks.add_task("a")
        tasks.done_task(1)
        with self.assertRaises(tasks.TaskError):
            tasks.done_task(1)


class TestRm(BaseTest):
    def test_rm(self):
        tasks.add_task("a")
        tasks.add_task("b")
        tasks.rm_task(1)
        items = tasks.list_tasks()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["id"], 2)

    def test_rm_missing(self):
        with self.assertRaises(tasks.TaskError):
            tasks.rm_task(999)

    def test_rm_resets_next_id_when_empty(self):
        tasks.add_task("a")
        tasks.rm_task(1)
        t = tasks.add_task("b")
        self.assertEqual(t["id"], 1)


class TestClear(BaseTest):
    def test_clear(self):
        tasks.add_task("a")
        tasks.add_task("b")
        tasks.add_task("c")
        tasks.done_task(1)
        tasks.done_task(3)
        n = tasks.clear_done()
        self.assertEqual(n, 2)
        self.assertEqual([t["id"] for t in tasks.list_tasks()], [2])

    def test_clear_nothing(self):
        tasks.add_task("a")
        self.assertEqual(tasks.clear_done(), 0)

    def test_clear_resets_next_id_when_empty(self):
        tasks.add_task("a")
        tasks.done_task(1)
        tasks.clear_done()
        self.assertEqual(tasks.add_task("b")["id"], 1)


class TestPersistence(BaseTest):
    def test_persistence(self):
        tasks.add_task("a")
        self.assertEqual(len(storage.load_data()["tasks"]), 1)

    def test_corrupted_file(self):
        self.data_path.write_text("not json", encoding="utf-8")
        with self.assertRaises(storage.StorageError):
            storage.load_data()

    def test_missing_file_returns_empty(self):
        data = storage.load_data()
        self.assertEqual(data["tasks"], [])
        self.assertEqual(data["next_id"], 1)


class TestColors(BaseTest):
    def test_no_color_by_default(self):
        colors.setup("never")
        tasks.add_task("a")
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["--no-color", "list"])
        self.assertNotIn("\033[", buf.getvalue())

    def test_color_flag(self):
        tasks.add_task("a")
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["--color", "list"])
        self.assertIn("\033[", buf.getvalue())

    def test_no_color_env(self):
        os.environ["NO_COLOR"] = "1"
        try:
            colors.setup("auto")
            self.assertFalse(colors.enabled())
        finally:
            os.environ.pop("NO_COLOR", None)


class TestCLI(BaseTest):
    def test_cli_add_and_list(self):
        self.assertEqual(main(["add", "Купить молоко"]), 0)
        self.assertEqual(main(["list"]), 0)

    def test_cli_bad_id(self):
        self.assertEqual(main(["done", "999"]), 1)
        self.assertEqual(main(["rm", "999"]), 1)

    def test_cli_help(self):
        with self.assertRaises(SystemExit) as cm:
            main(["--help"])
        self.assertEqual(cm.exception.code, 0)

    def test_cli_version(self):
        with self.assertRaises(SystemExit) as cm:
            main(["--version"])
        self.assertEqual(cm.exception.code, 0)

    def test_list_open_done_all(self):
        tasks.add_task("a")
        tasks.add_task("b")
        tasks.done_task(1)
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["list", "--open"])
        self.assertIn("2. b", buf.getvalue())
        self.assertNotIn("1. a", buf.getvalue())
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["list", "--done"])
        self.assertIn("1. a", buf.getvalue())
        self.assertNotIn("2. b", buf.getvalue())

    def test_list_mutually_exclusive(self):
        with self.assertRaises(SystemExit) as cm:
            main(["list", "--open", "--done"])
        self.assertEqual(cm.exception.code, 2)

    def test_list_verbose(self):
        tasks.add_task("a")
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["list", "-v"])
        self.assertIn("1. a", buf.getvalue())

    def test_cli_find(self):
        tasks.add_task("Купить молоко")
        tasks.add_task("Написать README")
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["find", "купить"])
        self.assertIn("Купить молоко", buf.getvalue())
        self.assertNotIn("README", buf.getvalue())

    def test_cli_edit(self):
        tasks.add_task("old")
        self.assertEqual(main(["edit", "1", "new"]), 0)
        self.assertEqual(tasks.list_tasks()[0]["text"], "new")

    def test_cli_clear(self):
        tasks.add_task("a")
        tasks.done_task(1)
        self.assertEqual(main(["clear"]), 0)
        self.assertEqual(tasks.list_tasks(), [])

    def test_cli_add_priority_due_tags(self):
        self.assertEqual(
            main(["add", "Сдать отчёт #работа #срочно", "--priority", "high", "--due", "2026-12-31"]),
            0,
        )
        t = tasks.list_tasks()[0]
        self.assertEqual(t["text"], "Сдать отчёт")
        self.assertEqual(t["tags"], ["работа", "срочно"])
        self.assertEqual(t["priority"], "high")
        self.assertEqual(t["due"], "2026-12-31")

    def test_cli_list_sort_priority(self):
        tasks.add_task("low", priority="low")
        tasks.add_task("high", priority="high")
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["list", "--sort", "priority"])
        out = buf.getvalue()
        self.assertLess(out.index("high"), out.index("low"))


class TestInteractive(BaseTest):
    def test_exit_on_empty(self):
        tasks.add_task("a")
        buf = io.StringIO()
        with patch("builtins.input", return_value=""):
            with redirect_stdout(buf):
                main(["list", "-i"])
        self.assertIn("a", buf.getvalue())

    def test_exit_on_q(self):
        tasks.add_task("a")
        with patch("builtins.input", side_effect=["q"]):
            with redirect_stdout(io.StringIO()):
                main(["list", "-i"])
        self.assertEqual(len(tasks.list_tasks()), 1)

    def test_done_in_interactive(self):
        tasks.add_task("a")
        buf = io.StringIO()
        with patch("builtins.input", side_effect=["done 1", ""]):
            with redirect_stdout(buf):
                main(["list", "-i"])
        self.assertTrue(tasks.list_tasks()[0]["done"])
        self.assertIn("Готово #1", buf.getvalue())

    def test_rm_in_interactive(self):
        tasks.add_task("a")
        tasks.add_task("b")
        with patch("builtins.input", side_effect=["rm 1", ""]):
            with redirect_stdout(io.StringIO()):
                main(["list", "-i"])
        self.assertEqual(len(tasks.list_tasks()), 1)

    def test_edit_in_interactive(self):
        tasks.add_task("old")
        with patch("builtins.input", side_effect=["edit 1 new", ""]):
            with redirect_stdout(io.StringIO()):
                main(["list", "-i"])
        self.assertEqual(tasks.list_tasks()[0]["text"], "new")

    def test_add_in_interactive(self):
        tasks.add_task("a")
        with patch("builtins.input", side_effect=["add b #тег", ""]):
            with redirect_stdout(io.StringIO()):
                main(["list", "-i"])
        items = tasks.list_tasks()
        self.assertEqual(len(items), 2)
        self.assertEqual(items[1]["text"], "b")
        self.assertEqual(items[1]["tags"], ["тег"])

    def test_unknown_command(self):
        tasks.add_task("a")
        buf = io.StringIO()
        with patch("builtins.input", side_effect=["foo", ""]):
            with redirect_stdout(buf):
                main(["list", "-i"])
        self.assertIn("Неизвестная команда", buf.getvalue())

    def test_bad_id_in_interactive(self):
        tasks.add_task("a")
        buf = io.StringIO()
        with patch("builtins.input", side_effect=["done 999", ""]):
            with redirect_stdout(buf):
                main(["list", "-i"])
        self.assertIn("Ошибка", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
