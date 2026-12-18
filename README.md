# todo-cli

Простой консольный менеджер задач. Хранит задачи локально в JSON-файле, без аккаунтов, серверов и внешних зависимостей.

## Установка

Требуется Python 3.8+.

    git clone https://github.com/1z1zqwer/todo-cli.git
    cd todo-cli
    pipx install .

Для разработки:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e .

## Использование

    todo add "Купить молоко #дом"
    todo add "Сдать отчёт" --priority high --due 2026-12-25
    todo list
    todo list --open --sort priority
    todo list --overdue
    todo list --tag дом
    todo find молоко
    todo edit 1 "Купить хлеб" --priority low
    todo done 1
    todo clear
    todo rm 1
    todo --help

## Команды

| Команда | Описание |
|---|---|
| `todo add "текст" [#теги]` | Добавить задачу |
| `todo add "текст" --priority high --due YYYY-MM-DD` | С приоритетом и дедлайном |
| `todo list` | Показать все задачи |
| `todo list --open` | Только невыполненные |
| `todo list --done` | Только выполненные |
| `todo list --overdue` | Просроченные |
| `todo list --today` | На сегодня |
| `todo list --week` | На неделю |
| `todo list --tag <тег>` | Фильтр по тегу |
| `todo list --priority high` | Фильтр по приоритету |
| `todo list --sort id\|created\|text\|due\|priority` | Сортировка |
| `todo list -v` | С датой создания |
| `todo find <текст>` | Найти по подстроке |
| `todo edit <id> ["текст"] [--priority] [--due]` | Изменить задачу |
| `todo done <id>` | Отметить выполненной |
| `todo rm <id>` | Удалить задачу |
| `todo clear` | Удалить все выполненные |
| `todo --version` | Версия |
| `todo --help` | Справка |

## Цвета

По умолчанию цвет включается автоматически, только если вывод идёт в терминал. Отключить: `--no-color` или `NO_COLOR=1`. Включить принудительно: `--color`.

## Fish completions

    mkdir -p ~/.config/fish/completions
    cp completions/todo.fish ~/.config/fish/completions/todo.fish

## Где хранятся данные

По умолчанию: `~/.local/share/todo/tasks.json`. Путь можно переопределить переменной `TODO_DATA_FILE`. Запись атомарная.

## Запуск без установки

    PYTHONPATH=src python -m todo_cli list

## Тесты


    python -m unittest discover -s tests -v

## Лицензия

MIT

