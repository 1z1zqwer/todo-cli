complete -c todo -f -n __fish_use_subcommand -a add -d "Добавить задачу"
complete -c todo -f -n __fish_use_subcommand -a list -d "Показать список задач"
complete -c todo -f -n __fish_use_subcommand -a find -d "Найти задачи по тексту"
complete -c todo -f -n __fish_use_subcommand -a edit -d "Изменить задачу"
complete -c todo -f -n __fish_use_subcommand -a done -d "Отметить выполненной"
complete -c todo -f -n __fish_use_subcommand -a rm -d "Удалить задачу"
complete -c todo -f -n __fish_use_subcommand -a clear -d "Удалить все выполненные"

complete -c todo -f -n "__fish_seen_subcommand_from add" -l priority -xa "low normal high" -d Приоритет
complete -c todo -f -n "__fish_seen_subcommand_from add" -l due -d "Дедлайн YYYY-MM-DD"

complete -c todo -f -n "__fish_seen_subcommand_from list" -l all -d "Все задачи"
complete -c todo -f -n "__fish_seen_subcommand_from list" -l open -d "Только невыполненные"
complete -c todo -f -n "__fish_seen_subcommand_from list" -l done -d "Только выполненные"
complete -c todo -f -n "__fish_seen_subcommand_from list" -l overdue -d Просроченные
complete -c todo -f -n "__fish_seen_subcommand_from list" -l today -d "На сегодня"
complete -c todo -f -n "__fish_seen_subcommand_from list" -l week -d "На неделю"
complete -c todo -f -n "__fish_seen_subcommand_from list" -l tag -d "Фильтр по тегу"
complete -c todo -f -n "__fish_seen_subcommand_from list" -l priority -xa "low normal high" -d "Фильтр по приоритету"
complete -c todo -f -n "__fish_seen_subcommand_from list" -l sort -xa "id created text due priority" -d Сортировка
complete -c todo -f -n "__fish_seen_subcommand_from list" -s v -l verbose -d "С датой создания"

complete -c todo -f -n "__fish_seen_subcommand_from find" -s v -l verbose -d "С датой создания"

complete -c todo -f -n "__fish_seen_subcommand_from edit" -l priority -xa "low normal high" -d Приоритет
complete -c todo -f -n "__fish_seen_subcommand_from edit" -l due -d "Дедлайн YYYY-MM-DD"
