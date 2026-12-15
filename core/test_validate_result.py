
import unittest

from analyzer import validate_result


def make_result():
    """Создаёт корректный результат анализа вакансии."""

    return {
        "match_score": 90,
        "remote_status": "yes",
        "remote_from_russia": "unknown",
        "employment_type": "unknown",
        "work_schedule": "unknown",
        "employer_in_russia": "unknown",
        "commercial_experience": "unknown",
        "reason": "Подходит кандидату.",
        "remote_evidence": "",
        "remote_from_russia_evidence": "",
        "employment_type_evidence": "",
        "work_schedule_evidence": "",
        "employer_evidence": "",
        "commercial_experience_evidence": "",
        "missing_skills": [],
        "experience_concerns": [],
    }


def make_data():
    """Создаёт тестовые данные вакансии."""

    return {
        "description": "Удалённо. Полная занятость.",
        "skills": [],
        "conditions": {},
        "work_format": [],
    }


class TestValidateResult(unittest.TestCase):

    def test_empty_and_none_list_items_are_removed(self):
        """None и пустые элементы должны удаляться из списков."""

        result = make_result()
        result["missing_skills"] = [
            "Python",
            None,
            "",
            "   ",
            "Django",
        ]

        validated = validate_result(result, make_data())

        self.assertEqual(
            validated["missing_skills"],
            ["Python", "Django"]
        )

    def test_nan_match_score(self):
        """NaN должен безопасно преобразоваться в нулевую оценку."""

        result = make_result()
        result["match_score"] = float("nan")

        validated = validate_result(result, make_data())

        self.assertEqual(validated["match_score"], 0)

    def test_infinity_match_score(self):
        """Infinity должен безопасно преобразоваться в нулевую оценку."""

        result = make_result()
        result["match_score"] = float("inf")

        validated = validate_result(result, make_data())

        self.assertEqual(validated["match_score"], 0)

    def test_invalid_match_score(self):
        """Некорректная оценка должна стать нулём."""

        result = make_result()
        result["match_score"] = "высокая"

        validated = validate_result(result, make_data())

        self.assertEqual(validated["match_score"], 0)

    def test_negative_match_score(self):
        """Отрицательная оценка должна стать нулём."""

        result = make_result()
        result["match_score"] = -10

        validated = validate_result(result, make_data())

        self.assertEqual(validated["match_score"], 0)

    def test_match_score_above_maximum(self):
        """Оценка выше 100 должна стать 100."""

        result = make_result()
        result["match_score"] = 150

        validated = validate_result(result, make_data())

        self.assertEqual(validated["match_score"], 100)

    def test_float_match_score(self):
        """Дробная оценка должна преобразоваться в целое число."""

        result = make_result()
        result["match_score"] = 75.9

        validated = validate_result(result, make_data())

        self.assertEqual(validated["match_score"], 75)

    def test_boolean_match_score(self):
        """Булево значение не должно считаться числовой оценкой."""

        result = make_result()
        result["match_score"] = True

        validated = validate_result(result, make_data())

        self.assertEqual(validated["match_score"], 0)

    def test_unknown_status(self):
        """Неизвестное значение статуса должно стать unknown."""

        result = make_result()
        result["remote_status"] = "sometimes"

        validated = validate_result(result, make_data())

        self.assertEqual(validated["remote_status"], "unknown")

    def test_missing_evidence(self):
        """Статус без подтверждающей цитаты не считается доказанным."""

        result = make_result()
        result["remote_from_russia"] = "yes"
        result["remote_from_russia_evidence"] = ""

        validated = validate_result(result, make_data())

        self.assertEqual(
            validated["remote_from_russia"],
            "unknown"
        )

    def test_evidence_not_found_in_source(self):
        """Evidence, отсутствующее в источнике, должно сбрасывать статус."""

        result = make_result()
        result["remote_from_russia"] = "yes"
        result["remote_from_russia_evidence"] = "Работа из любой точки мира"

        validated = validate_result(result, make_data())

        self.assertEqual(
            validated["remote_from_russia"],
            "unknown"
        )
        self.assertEqual(
            validated["remote_from_russia_evidence"],
            ""
        )

    def test_invalid_skills_type(self):
        """Вместо списка навыков пришла строка."""

        result = make_result()
        result["missing_skills"] = "Python, Django"

        validated = validate_result(result, make_data())

        self.assertEqual(validated["missing_skills"], [])

    def test_missing_description(self):
        """Отсутствующее описание не должно вызывать ошибку."""

        result = make_result()
        data = {
            "skills": [],
            "conditions": {},
            "work_format": [],
        }

        validated = validate_result(result, data)

        self.assertEqual(
            validated["remote_from_russia"],
            "unknown"
        )

    def test_invalid_reason_type(self):
        """Число вместо текста причины должно стать пустой строкой."""

        result = make_result()
        result["reason"] = 123

        validated = validate_result(result, make_data())

        self.assertEqual(validated["reason"], "")

    def test_invalid_experience_concerns_type(self):
        """Строка вместо списка замечаний должна стать пустым списком."""

        result = make_result()
        result["experience_concerns"] = "Недостаточно опыта"

        validated = validate_result(result, make_data())

        self.assertEqual(validated["experience_concerns"], [])

    def test_non_string_list_items(self):
        """Числа в списках должны безопасно преобразоваться в строки."""

        result = make_result()
        result["missing_skills"] = ["Python", 123, 4.5]

        validated = validate_result(result, make_data())

        self.assertEqual(
            validated["missing_skills"],
            ["Python", "123", "4.5"]
        )

    def test_nested_list_items_are_removed(self):
        """Вложенные списки и словари не должны попадать в навыки."""

        result = make_result()
        result["missing_skills"] = [
            "Python",
            ["Django", "Flask"],
            {"skill": "Redis"},
            "PostgreSQL",
        ]

        validated = validate_result(result, make_data())

        self.assertEqual(
            validated["missing_skills"],
            ["Python", "PostgreSQL"]
        )

if __name__ == "__main__":
    unittest.main(verbosity=2)
