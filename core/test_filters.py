
"""Тестирование предварительной фильтрации вакансий."""

import unittest

from core.filters import check_job, filter_jobs


class TestJobFilters(unittest.TestCase):

    def test_leading_word_does_not_trigger_lead_exclusion(self):
        """Слово Leading не должно считаться должностью Lead."""
        vacancy = self.make_vacancy(
            "Python Developer - Leading Fintech",
            ["Remote"]
        )

        result = check_job(vacancy)

        self.assertFalse(result["seniority_match"])
        self.assertTrue(result["eligible_for_analysis"])

    def make_vacancy(self, title, work_format):
        return {
            "title": title,
            "conditions": {
                "work_format": work_format
            }
        }

    def test_remote_python_vacancy_is_accepted(self):
        """Подтверждённая удалёнка допускается к анализу."""
        vacancy = self.make_vacancy(
            "Junior Python Developer",
            ["Удалённо"]
        )

        result = check_job(vacancy)

        self.assertTrue(result["suitable"])
        self.assertTrue(result["eligible_for_analysis"])
        self.assertEqual(result["remote_status"], "yes")

    def test_remote_and_hybrid_are_rejected(self):
        """Удалёнка вместе с гибридом не подходит."""
        vacancy = self.make_vacancy(
            "Python Developer",
            ["Удалённо", "Гибрид"]
        )

        result = check_job(vacancy)

        self.assertFalse(result["suitable"])
        self.assertFalse(result["eligible_for_analysis"])
        self.assertEqual(
            result["remote_status"],
            "mixed_or_not_remote"
        )

    def test_office_vacancy_is_rejected(self):
        """Работа в офисе исключается."""
        vacancy = self.make_vacancy(
            "Python Developer",
            ["На месте работодателя"]
        )

        result = check_job(vacancy)

        self.assertFalse(result["suitable"])
        self.assertFalse(result["eligible_for_analysis"])

    def test_unknown_work_format_is_sent_to_analysis(self):
        """Неизвестный формат передаётся на подробный анализ."""
        vacancy = self.make_vacancy(
            "Python Developer",
            []
        )

        result = check_job(vacancy)

        self.assertFalse(result["suitable"])
        self.assertTrue(result["eligible_for_analysis"])
        self.assertEqual(result["remote_status"], "unknown")
        self.assertTrue(result["needs_location_check"])

    def test_senior_vacancy_is_rejected(self):
        """Senior-вакансии исключаются."""
        vacancy = self.make_vacancy(
            "Senior Python Developer",
            ["Удалённо"]
        )

        result = check_job(vacancy)

        self.assertFalse(result["suitable"])
        self.assertFalse(result["eligible_for_analysis"])
        self.assertTrue(result["seniority_match"])

    def test_middle_vacancy_is_sent_to_analysis(self):
        """Middle не исключается автоматически."""
        vacancy = self.make_vacancy(
            "Middle Python Developer",
            ["Удалённо"]
        )

        result = check_job(vacancy)

        self.assertTrue(result["eligible_for_analysis"])
        self.assertFalse(result["seniority_match"])

    def test_django_vacancy_is_accepted(self):
        """Django-вакансии допускаются к анализу."""
        vacancy = self.make_vacancy(
            "Junior Django Developer",
            ["Удалённо"]
        )

        result = check_job(vacancy)

        self.assertTrue(result["suitable"])
        self.assertTrue(result["eligible_for_analysis"])

    def test_unknown_format_is_kept_by_filter_jobs(self):
        """Фильтр не удаляет вакансии с неизвестным форматом."""
        vacancy = self.make_vacancy(
            "Python Developer",
            []
        )

        result = filter_jobs([vacancy])

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "Python Developer")

    def test_office_format_is_removed_by_filter_jobs(self):
        """Фильтр удаляет офисные вакансии."""
        vacancy = self.make_vacancy(
            "Python Developer",
            ["На месте работодателя"]
        )

        result = filter_jobs([vacancy])

        self.assertEqual(len(result), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
