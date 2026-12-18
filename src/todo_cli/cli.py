"""CLI-интерфейс."""

import argparse
import sys
from datetime import datetime

from . import __version__, storage, tasks


def _fmt_date(iso: str) -> str:
    if not iso:
        return "—"
    try:
        dt = datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ")
        return dt.strftime("%d.%m.%Y %H:%M")
    except (ValueError, TypeError):
        return iso


def _print_task(t: dict, verbose: bool = False) -> None:
    mark = "x" if t.get("done") else " "
    if verbose:
        print(f"[{mark}] {t['id']}. {t['text']}  ({_fmt_date(t.get('created_at'))})")
    else:
        print(f"[{mark}] {t['id']}. {t['text']}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="todo",
        description="Простой консольный менеджер задач.",
        epilog=(
            "Примеры:\n"
            '  todo add "Купить молоко"\n'
            "  todo list\n"
            "  todo list --open\n"
            "  todo list -v\n"
            "  todo find молоко\n"
            '  todo edit 1 "Купить хлеб"\n'
            "  todo done 1\n"
            "  todo clear\n"
            "  todo rm 1\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"todo-cli {__version__}",
    )
    sub = parser.add_subparsers(dest="command")

    p_add = sub.add_parser("add", help="Добавить задачу")
    p_add.add_argument("text", help="Текст задачи")

    p_list = sub.add_parser("list", help="Показать список задач")
    group = p_list.add_mutually_exclusive_group()
    group.add_argument("--all", action="store_true", help="Показать все задачи")
    group.add_argument("--open", action="store_true", help="Только невыполненные")
    group.add_argument("--done", action="store_true", help="Только выполненные")
    p_list.add_argument("-v", "--verbose", action="store_true", help="Показать дату создания")

    p_find = sub.add_parser("find", help="Найти задачи по тексту")
    p_find.add_argument("query", help="Поисковый запрос")
    p_find.add_argument("-v", "--verbose", action="store_true", help="Показать дату создания")

    p_edit = sub.add_parser("edit", help="Изменить текст задачи")
    p_edit.add_argument("id", type=int, help="ID задачи")
    p_edit.add_argument("text", help="Новый текст задачи")

    p_done = sub.add_parser("done", help="Отметить задачу выполненной")
    p_done.add_argument("id", type=int, help="ID задачи")

    p_rm = sub.add_parser("rm", help="Удалить задачу")
    p_rm.add_argument("id", type=int, help="ID задачи")

    sub.add_parser("clear", help="Удалить все выполненные задачи")

    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 0

    try:
        if args.command == "add":
            t = tasks.add_task(args.text)
            print(f"Добавлено #{t['id']}: {t['text']}")

        elif args.command == "list":
            items = tasks.list_tasks()
            if args.open:
                items = [t for t in items if not t.get("done")]
            elif args.done:
                items = [t for t in items if t.get("done")]
            if not items:
                print("Список задач пуст.")
            else:
                for t in items:
                    _print_task(t, args.verbose)

        elif args.command == "find":
            items = tasks.find_tasks(args.query)
            if not items:
                print("Ничего не найдено.")
            else:
                for t in items:
                    _print_task(t, args.verbose)

        elif args.command == "edit":
            t = tasks.edit_task(args.id, args.text)
            print(f"Изменено #{t['id']}: {t['text']}")

        elif args.command == "done":
            t = tasks.done_task(args.id)
            print(f"Готово #{t['id']}: {t['text']}")

        elif args.command == "rm":
            t = tasks.rm_task(args.id)
            print(f"Удалено #{t['id']}: {t['text']}")

        elif args.command == "clear":
            n = tasks.clear_done()
            if n == 0:
                print("Нет выполненных задач.")
            else:
                print(f"Удалено выполненных: {n}")

    except (tasks.TaskError, storage.StorageError) as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
