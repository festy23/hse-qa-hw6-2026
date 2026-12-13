# ОКиТ · HW6. Статический анализ и CI

**Коновалов Иван, БПИ243**

[![Состояние проверок](https://github.com/festy23/hse-qa-hw6-2026/actions/workflows/static-analysis.yml/badge.svg?branch=main)](https://github.com/festy23/hse-qa-hw6-2026/actions/workflows/static-analysis.yml)

Python-клиент учебного сервера управляет регистрацией, сессиями и операциями со счётом. Набор включает 71 исходный тестовый случай и 22 дополнительных. Два системных теста используют Java-сервер из папки `server/`.

## Воспроизведение

Нужны Python 3.12 и Java 21 в PATH. В Linux или macOS из корня проекта выполните

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/checks.py
```

Сценарий последовательно запускает Black, Flake8, проверку сложности, Pyrefly, Vulture, Bandit и pytest. Он останавливается при первой ошибке. Результат записывается в `reports/factual_report.md`, отдельные журналы — в `reports/run/`. Локальный запуск перезаписывает эти файлы, поэтому для повторения проверки используйте копию архива.

Только тесты можно запустить через `python -m pytest -v`. По умолчанию фикстура сама запускает Java на свободном порту и создаёт базу во временной папке. Оставьте `SERVER_URL` незаданной для воспроизведения результатов. Переменная нужна только для отдельного внешнего учебного сервера.

## Где смотреть результаты

- [Аналитический отчёт](reports/analytical_report.md) объясняет исправления и исключения. Внутри есть ссылки на вывод до и после правок.
- [GitHub Actions](https://github.com/festy23/hse-qa-hw6-2026/actions/workflows/static-analysis.yml) выполняет [workflow](.github/workflows/static-analysis.yml) на `push` и `pull_request`. В сводке запуска опубликован Markdown-отчёт. Артефакт `hw6-report` содержит тот же отчёт и журналы.
- В сдаваемом ZIP файл `reports/factual_report.md` взят из артефакта итогового запуска на `main`. Ссылка на репозиторий лежит в [GitHubURL.txt](GitHubURL.txt).
- Материалы для разбора замечаний в тестах включают [полный вывод Bandit](reports/after/bandit-tests-raw.log) и [результат Vulture без списка исключений](reports/after/vulture-tests-raw.log).
