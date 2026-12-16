# todo-cli

Простой консольный менеджер задач. Хранит задачи локально в JSON-файле,
без аккаунтов, серверов и внешних зависимостей.

## Установка

Требуется Python 3.8+.

```bash
git clone https://github.com/1z1zqwer/todo-cli todo-cli
cd todo-cli
pip install -e .
```

После установки доступна команда `todo`.

## Использование

```bash
todo add "Купить молоко"
todo add "Написать README"
todo list
todo done 1
todo rm 2
todo --help
```

Пример вывода:

```
$ todo list
[ ] 1. Купить молоко
[ ] 2. Написать README

$ todo done 1
Готово #1: Купить молоко

$ todo list
[x] 1. Купить молоко
[ ] 2. Написать README
```

## Команды

| Команда                  | Описание                          |
|--------------------------|-----------------------------------|
| `todo add "текст"`       | Добавить задачу                   |
| `todo list`              | Показать все задачи               |
| `todo list --open`       | Только невыполненные              |
| `todo list --done`       | Только выполненные                |
| `todo list --all`        | Все задачи (то же, что `list`)    |
| `todo done <id>`         | Отметить задачу выполненной       |
| `todo rm <id>`           | Удалить задачу                    |
| `todo --help`            | Справка с примерами               |

## Где хранятся данные

По умолчанию: `~/.local/share/todo/tasks.json`.

Путь можно переопределить переменной окружения:

```bash
TODO_DATA_FILE=/path/to/tasks.json todo list
```

Формат файла:

```json
{
  "next_id": 3,
  "tasks": [
    {"id": 1, "text": "Купить молоко", "done": true, "created_at": "2026-12-16T10:00:00Z"},
    {"id": 2, "text": "Написать README", "done": false, "created_at": "2026-12-16T10:05:00Z"}
  ]
}
```

Файл записывается атомарно (временный файл + `os.replace`),
поэтому данные не теряются при обычном использовании.

## Запуск без установки

```bash
PYTHONPATH=src python -m todo_cli list
```

## Тесты

```bash
python -m unittest discover -s tests -v
```

## Лицензия

MIT
