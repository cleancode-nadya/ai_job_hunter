"""Тесты приоритизации удалённых вакансий."""

import unittest

from sources.hh import prioritize_remote_vacancies


class TestPrioritizeRemoteVacancies(unittest.TestCase):
    def test_remote_vacancies_are_first(self):
        vacancies = [
            {"id": "1", "conditions": {"work_format": ["Гибрид"]}},
            {"id": "2", "conditions": {"work_format": ["Удалённо"]}},
            {"id": "3", "conditions": {"work_format": ["На месте работодателя"]}},
        ]

        result = prioritize_remote_vacancies(vacancies)

        self.assertEqual(
            [vacancy["id"] for vacancy in result],
            ["2", "1", "3"],
        )

    def test_original_order_is_preserved_within_groups(self):
        vacancies = [
            {"id": "1", "conditions": {"work_format": ["Гибрид"]}},
            {"id": "2", "conditions": {"work_format": ["Удалённо"]}},
            {"id": "3", "conditions": {"work_format": ["Удалённо"]}},
            {"id": "4", "conditions": {"work_format": ["Офис"]}},
        ]

        result = prioritize_remote_vacancies(vacancies)

        self.assertEqual(
            [vacancy["id"] for vacancy in result],
            ["2", "3", "1", "4"],
        )

    def test_missing_work_format_does_not_cause_error(self):
        vacancies = [
            {"id": "1"},
            {"id": "2", "conditions": None},
            {"id": "3", "conditions": {"work_format": []}},
        ]

        result = prioritize_remote_vacancies(vacancies)

        self.assertEqual(len(result), 3)

    def test_original_list_is_not_modified(self):
        vacancies = [
            {"id": "1", "conditions": {"work_format": ["Гибрид"]}},
            {"id": "2", "conditions": {"work_format": ["Удалённо"]}},
        ]

        result = prioritize_remote_vacancies(vacancies)

        self.assertEqual(vacancies[0]["id"], "1")
        self.assertEqual(result[0]["id"], "2")


if __name__ == "__main__":
    unittest.main(verbosity=2)
