"""One ordered set of checks for the local run and GitHub Actions."""

import os
import platform
import shlex
import subprocess
import sys
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

OUT = Path("reports/run")
REPORT = Path("reports/factual_report.md")
STAGES = {
    "black": ["black --check --diff src tests"],
    "flake8": ["flake8 src --extend-ignore=CCR001"],
    "complexity": ["flake8 src --select=CCR001 --max-cognitive-complexity=7"],
    "pyrefly": ["pyrefly check"],
    "vulture": [
        "vulture src vulture_whitelist.py",
        "vulture tests scripts/test_whitelist.py",
    ],
    "bandit": [
        "bandit -r src",
        "bandit -r tests --baseline reports/bandit-tests-reviewed.json",
    ],
    "pytest": ["python -m pytest -v --tb=short"],
}


def run_stage(stage):
    OUT.mkdir(parents=True, exist_ok=True)
    for i, command in enumerate(STAGES[stage]):
        print(f"$ {command}", flush=True)
        result = subprocess.run(
            shlex.split(command),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=300,
        )
        log = OUT / f"{stage}-{i}.log"
        log.write_text(result.stdout, encoding="utf-8")
        log.with_suffix(".status").write_text(str(result.returncode))
        print(result.stdout, end="")
        if result.returncode:
            return result.returncode
    return 0


def report():
    sha = os.getenv("GITHUB_SHA", "локальная проверка")
    repo = os.getenv("GITHUB_REPOSITORY")
    run_id = os.getenv("GITHUB_RUN_ID")
    java = subprocess.run(
        ["java", "-version"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    ).stdout.splitlines()[0]
    packages = (
        "black",
        "flake8",
        "flake8-cognitive-complexity",
        "pyrefly",
        "vulture",
        "bandit",
        "pytest",
        "requests",
        "javaobj-py3",
        "types-requests",
    )
    versions = ", ".join(f"{p} {version(p)}" for p in packages)
    lines = [
        "# HW6 · Фактический отчёт",
        "",
        "**Коновалов Иван, БПИ243**",
        "",
        f"Версия проекта — `{sha}`  ",
        f"Время формирования — {datetime.now(timezone.utc):%d.%m.%Y %H:%M UTC}  ",
        f"Окружение — {platform.system()}, Python {platform.python_version()}, {java}  ",
        f"Инструменты — {versions}",
        "",
    ]
    if repo and run_id:
        lines += [
            f"[Запуск GitHub Actions](https://github.com/{repo}/actions/runs/{run_id})",
            "",
        ]
    lines += ["| Этап | Команда | Код |", "|---|---|---:|"]
    details = []
    successful = True
    for stage, commands in STAGES.items():
        for i, command in enumerate(commands):
            log = OUT / f"{stage}-{i}.log"
            status = log.with_suffix(".status")
            code = status.read_text().strip() if status.exists() else "не запускалась"
            successful &= code == "0"
            lines.append(f"| {stage} | `{command}` | {code} |")
            if log.exists():
                details += [
                    f"## {stage} · {command}",
                    "",
                    "````text",
                    log.read_text(encoding="utf-8").rstrip() or "(нет вывода)",
                    "````",
                    "",
                ]
    lines += [
        "",
        (
            "**Все проверки пройдены.**"
            if successful
            else "**Цепочка не завершена успешно.**"
        ),
        "",
        "Для tests/ Bandit сравнивает результат с разобранными предупреждениями. "
        "Полный список приведён в reports/bandit-tests-reviewed.json. "
        "Для src/ сравнение с базовым списком не применяется.",
        "",
    ]
    REPORT.write_text("\n".join(lines + details), encoding="utf-8")
    if summary := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as file:
            file.write(REPORT.read_text(encoding="utf-8"))
    return 0 if successful else 1


def main():
    key = sys.argv[1] if len(sys.argv) > 1 else "all"
    if key == "report":
        return report()
    if key in STAGES:
        return run_stage(key)
    if key != "all":
        raise SystemExit(f"Unknown check: {key}")
    OUT.mkdir(parents=True, exist_ok=True)
    for stage, commands in STAGES.items():
        for i in range(len(commands)):
            for ext in ("status", "log"):
                (OUT / f"{stage}-{i}.{ext}").unlink(missing_ok=True)
    for stage in STAGES:
        if run_stage(stage):
            break
    return report()


if __name__ == "__main__":
    sys.exit(main())
