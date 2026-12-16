#!/usr/bin/env python3
"""Структурная проверка карты эксперимента (только стандартная библиотека).

Проверяет, что в markdown-файле есть все обязательные разделы, они не пустые
и не состоят из заглушек, и что не вставлены очевидные секреты.

Важно: это НЕ проверка истинности гипотезы и НЕ доказательство спроса.
Валидатор не ходит в сеть, ничего не отправляет и не сохраняет наружу;
он только читает указанный локальный файл. Найденные «секреты» в вывод
не печатаются — сообщается лишь тип паттерна и номер строки.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# Заголовки в шаблоне: "## audience", "## audience — аудитория" и т. п.
REQUIRED_SECTIONS = (
    "audience",
    "problem",
    "evidence",
    "alternatives",
    "hypothesis",
    "metric_and_stop",
    "ethics_and_cost",
    "next_step_owner",
)

_PLACEHOLDERS = (
    "<заполнить",
    "<fill",
    "todo",
    "tbd",
    "lorem ipsum",
)

# Паттерны секретов: совпадающий текст намеренно не попадает в вывод.
_SECRET_PATTERNS = (
    ("приватный ключ", re.compile(r"BEGIN [A-Z ]*PRIVATE KEY")),
    ("ключ в формате sk-…", re.compile(r"\bsk-[A-Za-z0-9\-_]{16,}")),
    ("токен GitHub (ghp_…)", re.compile(r"\bghp_[A-Za-z0-9]{16,}")),
    ("токен GitHub (github_pat_…)", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{16,}")),
    ("AWS access key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    (
        "присваивание секрета (key/token/secret/password = …)",
        re.compile(r"(?i)\b(api[_-]?key|access[_-]?token|secret|password)\b\s*[:=]\s*\S+"),
    ),
)

_HEADING_RE = re.compile(r"^#{1,6}\s+(.*\S)\s*$")


def parse_sections(text: str) -> dict[str, str]:
    """Вернуть {ключ_раздела: текст_раздела} для заголовков из REQUIRED_SECTIONS."""
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in text.splitlines():
        match = _HEADING_RE.match(line)
        if match:
            heading = match.group(1).strip().lower()
            current = None
            for key in REQUIRED_SECTIONS:
                if heading == key or heading.startswith(key + " ") or heading.startswith(key + " —") or heading.startswith(key + " -"):
                    current = key
                    sections.setdefault(key, [])
                    break
            continue
        if current is not None:
            sections[current].append(line)
    return {key: "\n".join(lines).strip() for key, lines in sections.items()}


def _find_secret_problems(text: str) -> list[str]:
    problems: list[str] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for label, pattern in _SECRET_PATTERNS:
            if pattern.search(line):
                problems.append(f"похоже на секрет ({label}), строка {lineno} — удалите значение из файла")
                break
    return problems


def validate_text(text: str) -> list[str]:
    """Вернуть список проблем (пустой список = структурно заполнено)."""
    errors: list[str] = []
    sections = parse_sections(text)

    for key in REQUIRED_SECTIONS:
        if key not in sections:
            errors.append(f"нет обязательного раздела: ## {key}")
            continue
        content = sections[key]
        if not content:
            errors.append(f"раздел пустой: ## {key}")
            continue
        lowered = content.lower()
        for marker in _PLACEHOLDERS:
            if marker in lowered:
                errors.append(f"раздел не заполнен (осталась заглушка '{marker}'): ## {key}")
                break

    errors.extend(_find_secret_problems(text))
    return errors


def validate_file(path: Path) -> list[str]:
    if not path.is_file():
        return [f"файл не найден: {path}"]
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"не удалось прочитать файл {path}: {exc.__class__.__name__}"]
    return validate_text(text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Структурная проверка карты эксперимента (не доказывает спрос)."
    )
    parser.add_argument("path", type=Path, help="markdown-файл карты эксперимента")
    args = parser.parse_args(argv)

    errors = validate_file(args.path)
    if errors:
        print(f"НЕ ПРОЙДЕНО: {args.path}")
        for error in errors:
            print(f" - {error}")
        return 2
    print(f"OK: {args.path} — все обязательные разделы заполнены (это не доказательство спроса)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
