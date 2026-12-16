"""CLI-интерфейс."""

import argparse
import sys

from . import storage, tasks


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="todo",
        description="Простой консольный менеджер задач.",
        epilog=(
            "Примеры:\n"
            '  todo add "Купить молоко"\n'
            "  todo list\n"
            "  todo list --open\n"
            "  todo list --done\n"
            "  todo done 1\n"
            "  todo rm 1\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command")

    p_add = sub.add_parser("add", help="Добавить задачу")
    p_add.add_argument("text", help="Текст задачи")

    p_list = sub.add_parser("list", help="Показать список задач")
    group = p_list.add_mutually_exclusive_group()
    group.add_argument("--all", action="store_true", help="Показать все задачи")
    group.add_argument("--open", action="store_true", help="Только невыполненные")
    group.add_argument("--done", action="store_true", help="Только выполненные")

    p_done = sub.add_parser("done", help="Отметить задачу выполненной")
    p_done.add_argument("id", type=int, help="ID задачи")

    p_rm = sub.add_parser("rm", help="Удалить задачу")
    p_rm.add_argument("id", type=int, help="ID задачи")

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
                    mark = "x" if t.get("done") else " "
                    print(f"[{mark}] {t['id']}. {t['text']}")

        elif args.command == "done":
            t = tasks.done_task(args.id)
            print(f"Готово #{t['id']}: {t['text']}")

        elif args.command == "rm":
            t = tasks.rm_task(args.id)
            print(f"Удалено #{t['id']}: {t['text']}")

    except (tasks.TaskError, storage.StorageError) as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
