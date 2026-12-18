import io
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from todo_cli import storage, tasks
from todo_cli.cli import main


class BaseTest(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="todo-test-")
        self.data_path = Path(self.tmpdir) / "tasks.json"
        os.environ["TODO_DATA_FILE"] = str(self.data_path)

    def tearDown(self):
        os.environ.pop("TODO_DATA_FILE", None)
        shutil.rmtree(self.tmpdir, ignore_errors=True)


class TestAdd(BaseTest):
    def test_add_task(self):
        t = tasks.add_task("Купить молоко")
        self.assertEqual(t["id"], 1)
        self.assertEqual(t["text"], "Купить молоко")
        self.assertFalse(t["done"])

    def test_add_empty_raises(self):
        with self.assertRaises(tasks.TaskError):
            tasks.add_task("   ")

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


class TestFind(BaseTest):
    def test_find_case_insensitive(self):
        tasks.add_task("Купить молоко")
        tasks.add_task("Написать README")
        tasks.add_task("Купить хлеб")
        res = tasks.find_tasks("купить")
        self.assertEqual(len(res), 2)
        self.assertEqual({t["text"] for t in res}, {"Купить молоко", "Купить хлеб"})

    def test_find_empty_query(self):
        with self.assertRaises(tasks.TaskError):
            tasks.find_tasks("   ")

    def test_find_nothing(self):
        tasks.add_task("a")
        self.assertEqual(tasks.find_tasks("zzz"), [])


class TestEdit(BaseTest):
    def test_edit(self):
        tasks.add_task("старый текст")
        t = tasks.edit_task(1, "новый текст")
        self.assertEqual(t["text"], "новый текст")
        self.assertEqual(tasks.list_tasks()[0]["text"], "новый текст")

    def test_edit_empty_raises(self):
        tasks.add_task("a")
        with self.assertRaises(tasks.TaskError):
            tasks.edit_task(1, "   ")

    def test_edit_missing(self):
        with self.assertRaises(tasks.TaskError):
            tasks.edit_task(999, "x")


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
        items = tasks.list_tasks()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["id"], 2)

    def test_clear_nothing(self):
        tasks.add_task("a")
        self.assertEqual(tasks.clear_done(), 0)

    def test_clear_resets_next_id_when_empty(self):
        tasks.add_task("a")
        tasks.done_task(1)
        tasks.clear_done()
        t = tasks.add_task("b")
        self.assertEqual(t["id"], 1)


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
        out = buf.getvalue()
        self.assertIn("2. b", out)
        self.assertNotIn("1. a", out)

        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["list", "--done"])
        out = buf.getvalue()
        self.assertIn("1. a", out)
        self.assertNotIn("2. b", out)

        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["list", "--all"])
        out = buf.getvalue()
        self.assertIn("1. a", out)
        self.assertIn("2. b", out)

    def test_list_mutually_exclusive(self):
        with self.assertRaises(SystemExit) as cm:
            main(["list", "--open", "--done"])
        self.assertEqual(cm.exception.code, 2)

    def test_list_verbose(self):
        tasks.add_task("a")
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["list", "-v"])
        out = buf.getvalue()
        self.assertIn("1. a", out)
        self.assertIn("(", out)

    def test_cli_find(self):
        tasks.add_task("Купить молоко")
        tasks.add_task("Написать README")
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["find", "купить"])
        out = buf.getvalue()
        self.assertIn("Купить молоко", out)
        self.assertNotIn("README", out)

    def test_cli_edit(self):
        tasks.add_task("old")
        self.assertEqual(main(["edit", "1", "new"]), 0)
        self.assertEqual(tasks.list_tasks()[0]["text"], "new")

    def test_cli_clear(self):
        tasks.add_task("a")
        tasks.done_task(1)
        self.assertEqual(main(["clear"]), 0)
        self.assertEqual(tasks.list_tasks(), [])


if __name__ == "__main__":
    unittest.main()
