
import unittest
from unittest.mock import Mock, patch

from core.analyzer import analyze_vacancy


class TestAnalyzeVacancy(unittest.TestCase):

    def test_empty_description_raises_value_error(self):
        """Проверяем, что вакансия без описания отклоняется."""

        vacancy = {
            "title": "Junior Python Developer",
            "company": "Тестовая компания",
            "description": "",
            "link": "https://example.com",
            "skills": ["Python"],
            "conditions": {},
        }

        with self.assertRaises(ValueError):
            analyze_vacancy(Mock(), vacancy, "Текст резюме")

    @patch("core.analyzer.determine_decision", return_value="apply")
    @patch("core.analyzer.check_position", return_value=("suitable", ""))
    @patch(
        "core.analyzer.determine_remote_status",
        return_value=("yes", "Удалённая работа"),
    )
    @patch("core.analyzer.request_analysis_json")
    @patch(
        "core.analyzer.build_analysis_prompt",
        return_value="Тестовый запрос",
    )
    def test_successful_analysis_returns_vacancy_data(
        self,
        mock_prompt,
        mock_request,
        mock_remote,
        mock_position,
        mock_decision,
    ):
        """Проверяем успешный анализ и сохранение данных вакансии."""

        vacancy = {
            "title": "Junior Python Developer",
            "company": "Тестовая компания",
            "description": "Разработка на Python и Django.",
            "link": "https://example.com",
            "skills": ["Python", "Django"],
            "conditions": {
                "work_format": ["Удалённо"]
            },
        }

        mock_request.return_value = {
            "match_score": 90,
            "remote_status": "unknown",
            "remote_from_russia": "unknown",
            "employment_type": "unknown",
            "work_schedule": "unknown",
            "employer_in_russia": "unknown",
            "commercial_experience": "unknown",
            "reason": "Вакансия подходит.",
            "remote_evidence": "",
            "remote_from_russia_evidence": "",
            "employment_type_evidence": "",
            "work_schedule_evidence": "",
            "employer_evidence": "",
            "commercial_experience_evidence": "",
            "missing_skills": [],
            "experience_concerns": [],
        }

        result = analyze_vacancy(
            Mock(),
            vacancy,
            "Текст резюме",
        )

        self.assertEqual(result["title"], "Junior Python Developer")
        self.assertEqual(result["company"], "Тестовая компания")
        self.assertEqual(result["link"], "https://example.com")
        self.assertEqual(result["skills"], ["Python", "Django"])
        self.assertEqual(result["decision"], "apply")
        self.assertEqual(result["remote_status"], "yes")

    @patch("core.analyzer.determine_decision", return_value="skip")
    @patch(
        "core.analyzer.detect_commercial_experience",
        return_value=(
            "required",
            "Обязателен опыт работы с коммерческими проектами",
        ),
    )
    @patch("core.analyzer.check_position", return_value=("suitable", ""))
    @patch(
        "core.analyzer.determine_remote_status",
        return_value=("yes", "Удалённая работа"),
    )
    @patch("core.analyzer.request_analysis_json")
    @patch(
        "core.analyzer.build_analysis_prompt",
        return_value="Тестовый запрос",
    )
    def test_commercial_experience_is_checked_by_python(
        self,
        mock_prompt,
        mock_request,
        mock_remote,
        mock_position,
        mock_commercial,
        mock_decision,
    ):
        """Python должен учитывать обязательный коммерческий опыт."""

        vacancy = {
            "title": "Junior Python Developer",
            "company": "Тестовая компания",
            "description": (
                "Обязателен опыт работы с коммерческими проектами."
            ),
            "link": "https://example.com",
            "skills": ["Python"],
            "conditions": {},
        }

        mock_request.return_value = {
            "match_score": 95,
            "remote_status": "unknown",
            "remote_from_russia": "unknown",
            "employment_type": "unknown",
            "work_schedule": "unknown",
            "employer_in_russia": "unknown",
            "commercial_experience": "unknown",
            "reason": "Вакансия подходит.",
            "remote_evidence": "",
            "remote_from_russia_evidence": "",
            "employment_type_evidence": "",
            "work_schedule_evidence": "",
            "employer_evidence": "",
            "commercial_experience_evidence": "",
            "missing_skills": [],
            "experience_concerns": [],
        }

        result = analyze_vacancy(
            Mock(),
            vacancy,
            "Текст резюме",
        )

        self.assertEqual(result["commercial_experience"], "required")
        self.assertEqual(
            result["commercial_experience_evidence"],
            "Обязателен опыт работы с коммерческими проектами",
        )
        self.assertEqual(result["decision"], "skip")

    def test_gigachat_error_does_not_return_apply(self):
        """Ошибка GigaChat не должна приводить к рекомендации apply."""

        vacancy = {
            "title": "Junior Python Developer",
            "company": "Тестовая компания",
            "description": "Разработка на Python.",
            "link": "https://example.com",
            "skills": ["Python"],
            "conditions": {},
        }

        with patch(
            "core.analyzer.build_analysis_prompt",
            return_value="Тестовый запрос",
        ):
            with patch(
                "core.analyzer.request_analysis_json",
                side_effect=ValueError(
                    "Не удалось получить корректный JSON от GigaChat"
                ),
            ):
                with self.assertRaises(ValueError):
                    analyze_vacancy(
                        Mock(),
                        vacancy,
                        "Текст резюме",
                    )


if __name__ == "__main__":
    unittest.main()
