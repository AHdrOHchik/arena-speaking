"""Тесты tools/check_experiment_card.py (только стандартная библиотека).

Запуск: python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

from check_experiment_card import validate_file, validate_text  # noqa: E402

VALID_CARD = """\
# Карта эксперимента

## audience
Внутренняя проверка: владелец репозитория и два агента (пример структуры).

## problem
Без единой формы гипотезы обсуждение продукта уходит в предположения.

## evidence
Источник — аудит репозитория 2026-12-16: strategy.md отсутствует.

## alternatives
Свободный текст в переписке без структуры и критерия остановки.

## hypothesis
Если гипотеза записана картой, то проверяющий находит метрику и stop за минуту.

## metric_and_stop
Метрика: карта заполнена и проверена человеком. Stop: если через 7 дней карта не использована — инструмент убираем.

## ethics_and_cost
Затраты: только локальный файл. Персональных данных и внешних действий нет.

## next_step_owner
Следующий шаг выполняет стратег, проверка — 2026-12-23.
"""


class ValidateTextTest(unittest.TestCase):
    def test_valid_card_passes(self) -> None:
        self.assertEqual(validate_text(VALID_CARD), [])

    def test_missing_section_fails(self) -> None:
        broken = VALID_CARD.replace("## hypothesis\n", "")
        errors = validate_text(broken)
        self.assertTrue(any("hypothesis" in e for e in errors), errors)

    def test_empty_section_fails(self) -> None:
        broken = VALID_CARD.replace(
            "Метрика: карта заполнена и проверена человеком. "
            "Stop: если через 7 дней карта не использована — инструмент убираем.\n",
            "",
        )
        errors = validate_text(broken)
        self.assertTrue(any("metric_and_stop" in e and "пустой" in e for e in errors), errors)

    def test_placeholder_fails(self) -> None:
        broken = VALID_CARD.replace("Внутренняя проверка: владелец репозитория и два агента (пример структуры).", "<заполнить: аудитория>")
        errors = validate_text(broken)
        self.assertTrue(any("audience" in e for e in errors), errors)

    def test_secret_assignment_fails_without_leaking_value(self) -> None:
        # Значение собираем в рантайме, чтобы в репозитории не было
        # токеноподобных литералов (и ложных срабатываний сканеров секретов).
        fake_value = "x" * 24
        broken = VALID_CARD + f"\napi_key = {fake_value}\n"
        errors = validate_text(broken)
        self.assertTrue(any("секрет" in e for e in errors), errors)
        self.assertFalse(any(fake_value in e for e in errors), errors)

    def test_prefixed_secret_fails(self) -> None:
        broken = VALID_CARD + "\n" + "ключ: " + "ghp_" + "1" * 20 + "\n"
        errors = validate_text(broken)
        self.assertTrue(any("секрет" in e for e in errors), errors)


class ValidateFileTest(unittest.TestCase):
    def test_missing_file_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            errors = validate_file(Path(tmp) / "nope.md")
        self.assertTrue(any("не найден" in e for e in errors), errors)

    def test_valid_file_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "card.md"
            path.write_text(VALID_CARD, encoding="utf-8")
            self.assertEqual(validate_file(path), [])


if __name__ == "__main__":
    unittest.main()
