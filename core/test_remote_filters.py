"""Проверка определения удалённого формата работы без GigaChat."""

import unittest

from analyzer import determine_remote_status


class TestRemoteFilters(unittest.TestCase):
    def test_remote_and_hybrid_must_be_rejected(self):
        vacancy_data = {
            "work_format": ["Удалённо", "Гибрид"],
            "description": "Возможен удалённый и гибридный формат работы.",
        }

        status, evidence = determine_remote_status(vacancy_data)

        self.assertEqual(status, "no")
        self.assertTrue(evidence)

    def test_office_only_must_be_rejected(self):
        vacancy_data = {
            "work_format": ["На месте работодателя"],
            "description": "Работа в офисе компании.",
        }

        status, evidence = determine_remote_status(vacancy_data)

        self.assertEqual(status, "no")
        self.assertTrue(evidence)

    def test_missing_work_format_must_remain_unknown(self):
        vacancy_data = {
            "work_format": [],
            "description": "Ищем Python-разработчика. Условия обсуждаются на собеседовании.",
        }

        status, evidence = determine_remote_status(vacancy_data)

        self.assertEqual(status, "unknown")
        self.assertEqual(evidence, "")

    def test_remote_only_must_be_accepted(self):
        vacancy_data = {
            "work_format": ["Удалённо"],
            "description": "Полностью удалённая работа.",
        }

        status, evidence = determine_remote_status(vacancy_data)

        self.assertEqual(status, "yes")
        self.assertTrue(evidence)


if __name__ == "__main__":
    unittest.main(verbosity=2)
