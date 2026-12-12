
import unittest
from unittest.mock import Mock

from analyzer import request_analysis_json


def make_valid_response():
    """Создаёт корректный ответ со всеми обязательными полями."""

    return {
        "match_score": 90,
        "remote_status": "yes",
        "remote_from_russia": "yes",
        "employment_type": "full",
        "work_schedule": "full_day",
        "employer_in_russia": "yes",
        "commercial_experience": "not_required",
        "reason": "Подходит кандидату.",
        "remote_evidence": "Удалённо",
        "remote_from_russia_evidence": "Работа из России разрешена.",
        "employment_type_evidence": "Полная занятость.",
        "work_schedule_evidence": "Полный рабочий день.",
        "employer_evidence": "Компания работает в России.",
        "commercial_experience_evidence": "Без коммерческого опыта.",
        "missing_skills": [],
        "experience_concerns": [],
    }


def make_client(response_text):
    """Создаёт имитацию ответа GigaChat."""

    client = Mock()
    client.chat.return_value.choices = [
        Mock(message=Mock(content=response_text))
    ]

    return client


class TestRequestAnalysisJson(unittest.TestCase):

    def test_valid_json(self):
        """Проверяем обычный корректный JSON."""

        expected = make_valid_response()
        client = make_client(
            __import__("json").dumps(expected, ensure_ascii=False)
        )

        result = request_analysis_json(client, "Тестовый запрос")

        self.assertEqual(result, expected)
        client.chat.assert_called_once()

    def test_json_inside_markdown(self):
        """Проверяем JSON внутри Markdown-блока."""

        expected = make_valid_response()
        response_text = (
            "Вот результат анализа:\n"
            "```json\n"
            + __import__("json").dumps(expected, ensure_ascii=False)
            + "\n```\n"
        )

        client = make_client(response_text)

        result = request_analysis_json(client, "Тестовый запрос")

        self.assertEqual(result, expected)

    def test_repairable_json(self):
        """Проверяем восстановление JSON с пропущенной запятой."""

        expected = make_valid_response()

        json_text = (
            '{"match_score": 90 '
            '"remote_status": "yes", '
            '"remote_from_russia": "yes"}'
        )

        # Добавляем остальные обязательные поля.
        for field, value in expected.items():
            if field not in {
                "match_score",
                "remote_status",
                "remote_from_russia",
            }:
                json_text = json_text[:-1] + (
                    ', "' + field + '": '
                    + __import__("json").dumps(value, ensure_ascii=False)
                    + '}'
                )

        client = make_client(json_text)

        result = request_analysis_json(client, "Тестовый запрос")

        self.assertIsInstance(result, dict)
        self.assertEqual(result["match_score"], 90)
        self.assertEqual(result["remote_status"], "yes")

    def test_invalid_response_twice(self):
        """Проверяем ошибку после двух некорректных ответов."""

        client = make_client("Это не JSON")

        with self.assertRaises(ValueError):
            request_analysis_json(client, "Тестовый запрос")

        self.assertEqual(client.chat.call_count, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
