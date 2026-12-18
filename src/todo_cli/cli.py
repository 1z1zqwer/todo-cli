import argparse
import sys
from datetime import datetime

from . import __version__, colors, storage, tasks


def _fmt_date(iso: str) -> str:
    if not iso:
        return "—"
    try:
        dt = datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ")
        return dt.strftime("%d.%m.%Y %H:%M")
    except (ValueError, TypeError):
        return iso


def _fmt_due(due: str) -> str:
    try:
        return datetime.strptime(due, "%Y-%m-%d").strftime("%d.%m.%Y")
    except (ValueError, TypeError):
        return due


def _is_overdue(due: str) -> bool:
    try:
        return datetime.strptime(due, "%Y-%m-%d").date() < datetime.now().date()
    except (ValueError, TypeError):
        return False


def _is_today(due: str) -> bool:
    try:
        return datetime.strptime(due, "%Y-%m-%d").date() == datetime.now().date()
    except (ValueError, TypeError):
        return False


def _print_task(t: dict, verbose: bool = False) -> None:
    done = t.get("done", False)
    priority = t.get("priority", "normal")
    tags = t.get("tags", [])
    due = t.get("due")
    if done:
        mark = colors.c("[x]", colors.GREEN)
    elif priority == "high":
        mark = colors.c("[!]", colors.RED)
    elif priority == "low":
        mark = colors.c("[.]", colors.DIM)
    else:
        mark = colors.c("[ ]", colors.YELLOW)
    body = f"{t['id']}. {t['text']}"
    if done:
        body = colors.c(body, colors.DIM)
    extras = []
    if tags:
        tags_str = " ".join(f"[{x}]" for x in tags)
        extras.append(colors.c(tags_str, colors.CYAN))
    if due:
        due_str = f"до {_fmt_due(due)}"
        if _is_overdue(due):
            due_str = colors.c(due_str, colors.RED)
        elif _is_today(due):
            due_str = colors.c(due_str, colors.YELLOW)
        extras.append(due_str)
    if verbose:
        extras.append(colors.c(f"({_fmt_date(t.get('created_at'))})", colors.DIM))
    line = f"{mark} {body}"
    if extras:
        line += "  " + " ".join(extras)
    print(line)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="todo",
        description="Простой консольный менеджер задач.",
        epilog=(
            "Примеры:\n"
            '  todo add "Купить молоко #дом"\n'
            '  todo add "Сдать отчёт" --priority high --due 2026-12-25\n'
            "  todo list\n"
            "  todo list -i\n"
            "  todo list --open --sort priority\n"
            "  todo list --overdue\n"
            "  todo list --tag дом\n"
            "  todo find молоко\n"
            '  todo edit 1 "Купить хлеб" --priority low\n'
            "  todo done 1\n"
            "  todo clear\n"
            "  todo rm 1\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"todo-cli {__version__}")
    color_g = parser.add_mutually_exclusive_group()
    color_g.add_argument("--color", action="store_true", help="Всегда цветной вывод")
    color_g.add_argument("--no-color", action="store_true", help="Без цветов")
    sub = parser.add_subparsers(dest="command")
    p_add = sub.add_parser("add", help="Добавить задачу")
    p_add.add_argument("text", help="Текст задачи (можно с #тегами)")
    p_add.add_argument("--priority", choices=tasks.PRIORITIES, default="normal", help="Приоритет")
    p_add.add_argument("--due", help="Дедлайн YYYY-MM-DD")
    p_list = sub.add_parser("list", help="Показать список задач")
    status = p_list.add_mutually_exclusive_group()
    status.add_argument("--all", action="store_true", help="Все задачи")
    status.add_argument("--open", action="store_true", help="Только невыполненные")
    status.add_argument("--done", action="store_true", help="Только выполненные")
    due_g = p_list.add_mutually_exclusive_group()
    due_g.add_argument("--overdue", action="store_true", help="Просроченные")
    due_g.add_argument("--today", action="store_true", help="На сегодня")
    due_g.add_argument("--week", action="store_true", help="На неделю")
    p_list.add_argument("--tag", help="Фильтр по тегу")
    p_list.add_argument("--priority", choices=tasks.PRIORITIES, help="Фильтр по приоритету")
    p_list.add_argument("--sort", choices=tasks.SORT_KEYS, default="id", help="Сортировка (по умолчанию id)")
    p_list.add_argument("-v", "--verbose", action="store_true", help="Показать дату создания")
    p_list.add_argument("-i", "--interactive", action="store_true", help="Интерактивный режим")
    p_find = sub.add_parser("find", help="Найти задачи по тексту")
    p_find.add_argument("query", help="Поисковый запрос")
    p_find.add_argument("-v", "--verbose", action="store_true", help="Показать дату создания")
    p_edit = sub.add_parser("edit", help="Изменить задачу")
    p_edit.add_argument("id", type=int, help="ID задачи")
    p_edit.add_argument("text", nargs="?", help="Новый текст (можно с #тегами)")
    p_edit.add_argument("--priority", choices=tasks.PRIORITIES, help="Приоритет")
    p_edit.add_argument("--due", help="Дедлайн YYYY-MM-DD (пустое значение — убрать)")
    p_done = sub.add_parser("done", help="Отметить задачу выполненной")
    p_done.add_argument("id", type=int, help="ID задачи")
    p_rm = sub.add_parser("rm", help="Удалить задачу")
    p_rm.add_argument("id", type=int, help="ID задачи")
    sub.add_parser("clear", help="Удалить все выполненные задачи")
    return parser


def _resolve_due_flag(args):
    if getattr(args, "overdue", False):
        return "overdue"
    if getattr(args, "today", False):
        return "today"
    if getattr(args, "week", False):
        return "week"
    return None


def _interactive_handle(line: str) -> None:
    first_space = line.find(" ")
    if first_space == -1:
        cmd = line.lower()
        rest = ""
    else:
        cmd = line[:first_space].lower()
        rest = line[first_space + 1:].strip()
    try:
        if cmd == "done":
            task_id = int(rest)
            t = tasks.done_task(task_id)
            print(f"Готово #{t['id']}: {t['text']}")
        elif cmd == "rm":
            task_id = int(rest)
            t = tasks.rm_task(task_id)
            print(f"Удалено #{t['id']}: {t['text']}")
        elif cmd == "edit":
            id_str, _, text = rest.partition(" ")
            task_id = int(id_str)
            if not text.strip():
                print("Ошибка: укажите новый текст.")
                return
            t = tasks.edit_task(task_id, text=text)
            print(f"Изменено #{t['id']}: {t['text']}")
        elif cmd == "add":
            if not rest:
                print("Ошибка: укажите текст задачи.")
                return
            t = tasks.add_task(rest)
            print(f"Добавлено #{t['id']}: {t['text']}")
        else:
            print("Неизвестная команда. Примеры: done 1, rm 2, edit 3 новый текст, add купить молоко")
    except (tasks.TaskError, storage.StorageError, ValueError) as e:
        print(f"Ошибка: {e}")


def _interactive_loop(args) -> None:
    try:
        while True:
            items = tasks.query_tasks(
                text_contains=None,
                open_only=args.open,
                done_only=args.done,
                tag=args.tag,
                priority=args.priority,
                due=_resolve_due_flag(args),
                sort_by=args.sort,
            )
            if not items:
                print("Список задач пуст.")
            else:
                for t in items:
                    _print_task(t, args.verbose)
            try:
                line = input(
                    "\nЧто сделать? (done N, rm N, edit N текст, add текст, пусто — выход): "
                ).strip()
            except EOFError:
                break
            if not line or line.lower() in ("q", "quit", "exit"):
                break
            _interactive_handle(line)
    except KeyboardInterrupt:
        print()


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.no_color:
        colors.setup("never")
    elif args.color:
        colors.setup("always")
    else:
        colors.setup("auto")
    if args.command is None:
        parser.print_help()
        return 0
    try:
        if args.command == "add":
            t = tasks.add_task(args.text, priority=args.priority, due=args.due)
            print(f"Добавлено #{t['id']}: {t['text']}")
        elif args.command == "list":
            if args.interactive:
                _interactive_loop(args)
                return 0
            items = tasks.query_tasks(
                text_contains=None,
                open_only=args.open,
                done_only=args.done,
                tag=args.tag,
                priority=args.priority,
                due=_resolve_due_flag(args),
                sort_by=args.sort,
            )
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
            t = tasks.edit_task(
                args.id,
                text=args.text,
                priority=args.priority,
                due=args.due if args.due is not None else "__unset__",
            )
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
