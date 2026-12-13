# ОКиТ. Домашнее задание 6. Статический анализ и CI

Коновалов Иван, БПИ243

Клиент на Python регистрирует пользователей на учебном сервере, открывает и закрывает сессии, запрашивает баланс и меняет сумму на счёте. Из 93 тестов 71 был в исходном проекте. Один из 22 новых тестов проверяет выход из сессии с номером 0.

## Как запустить проверки

Для запуска нужны Python 3.12 и Java 21. Команды для Linux и macOS выполняйте из корня проекта.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/checks.py
```

Скрипт запускает Black, Flake8, проверку когнитивной сложности, Pyrefly, Vulture, Bandit и pytest. При первой ошибке скрипт останавливается. Отчёт каждого запуска сохраняется в `reports/factual_report.md`. Журналы каждой команды хранятся в `reports/run/`. Запускайте скрипт в копии проекта, если хотите сохранить отчёт из архива.

Чтобы запустить только тесты, выполните `python -m pytest -v`. Два системных теста используют Java-сервер из `server/`. Если переменная `SERVER_URL` не задана, pytest запускает сервер на свободном порту и создаёт временную базу. Для проверки на другом сервере укажите его адрес в `SERVER_URL`.

## Отчёты

В [аналитическом отчёте](reports/analytical_report.md) разобраны ошибки и приведены журналы до и после исправлений. В разделе 6 есть [вывод Bandit](reports/after/bandit-tests-raw.log) и [вывод Vulture](reports/after/vulture-tests-raw.log) для тестов без исключений.

[GitHub Actions](https://github.com/festy23/hse-qa-hw6-2026/actions/workflows/static-analysis.yml) запускает [проверки](.github/workflows/static-analysis.yml) при `push` и `pull_request`. В сводке каждого запуска есть фактический отчёт. Его можно скачать вместе с журналами в составе артефакта `hw6-report`.

В архив включён отчёт для ветки `main`. Он лежит в `reports/factual_report.md`. Ссылка на публичный репозиторий указана в [GitHubURL.txt](GitHubURL.txt).
