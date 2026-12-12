
import unittest

from analyzer import get_vacancy_data


class TestGetVacancyData(unittest.TestCase):

    def test_complete_vacancy(self):
        """Проверяем обработку полностью заполненной вакансии."""
        vacancy = {
            "title": "Junior Python Developer",
            "company": "Тестовая компания",
            "description": "Разработка на Python.",
            "link": "https://example.com",
            "skills": ["Python", "Django"],
            "conditions": {
                "employment": "Полная занятость",
                "work_format": ["Удалённо"],
            },
        }

        result = get_vacancy_data(vacancy)

        self.assertEqual(result["title"], "Junior Python Developer")
        self.assertEqual(result["company"], "Тестовая компания")
        self.assertEqual(result["skills"], ["Python", "Django"])
        self.assertEqual(result["work_format"], ["Удалённо"])

    def test_empty_vacancy(self):
        """Пустая вакансия должна обрабатываться без ошибки."""
        result = get_vacancy_data({})

        self.assertEqual(result["title"], "Не указано")
        self.assertEqual(result["company"], "Не указана")
        self.assertEqual(result["description"], "")
        self.assertEqual(result["link"], "")
        self.assertEqual(result["skills"], [])
        self.assertEqual(result["conditions"], {})
        self.assertEqual(result["work_format"], [])

    def test_missing_description(self):
        """Отсутствующее описание не должно вызывать ошибку."""
        vacancy = {
            "title": "Python Developer",
            "company": "Тестовая компания",
        }

        result = get_vacancy_data(vacancy)

        self.assertEqual(result["description"], "")

    def test_missing_skills(self):
        """Отсутствующие навыки должны заменяться пустым списком."""
        result = get_vacancy_data({"title": "Python Developer"})

        self.assertEqual(result["skills"], [])

    def test_invalid_skills_type(self):
        """Строка вместо списка навыков должна заменяться пустым списком."""
        vacancy = {"skills": "Python, Django"}

        result = get_vacancy_data(vacancy)

        self.assertEqual(result["skills"], [])

    def test_invalid_conditions_type(self):
        """Некорректные условия должны заменяться пустым словарём."""
        vacancy = {"conditions": "Удалённо"}

        result = get_vacancy_data(vacancy)

        self.assertEqual(result["conditions"], {})
        self.assertEqual(result["work_format"], [])

    def test_work_format_string(self):
        """Строковый формат работы должен преобразовываться в список."""
        vacancy = {"work_format": "Удалённо"}

        result = get_vacancy_data(vacancy)

        self.assertEqual(result["work_format"], ["Удалённо"])

    def test_missing_company(self):
        """Отсутствующая компания должна получать значение по умолчанию."""
        result = get_vacancy_data({})

        self.assertEqual(result["company"], "Не указана")

    def test_none_vacancy(self):
        """None вместо вакансии не должен вызывать ошибку."""
        result = get_vacancy_data(None)

        self.assertEqual(result["title"], "Не указано")
        self.assertEqual(result["company"], "Не указана")
        self.assertEqual(result["skills"], [])
        self.assertEqual(result["conditions"], {})

    def test_string_instead_of_vacancy(self):
        """Строка вместо словаря вакансии не должна вызывать ошибку."""
        result = get_vacancy_data("Python Developer")

        self.assertEqual(result["title"], "Не указано")
        self.assertEqual(result["company"], "Не указана")

    def test_none_title_and_company(self):
        """None в названии и компании должен заменяться значениями по умолчанию."""
        vacancy = {
            "title": None,
            "company": None,
        }

        result = get_vacancy_data(vacancy)

        self.assertEqual(result["title"], "Не указано")
        self.assertEqual(result["company"], "Не указана")


    def test_skills_with_none_and_numbers(self):
        """Проверяем удаление некорректных значений из списка навыков."""
        vacancy = {
            "skills": ["Python", None, 123, "Django"]
        }

        result = get_vacancy_data(vacancy)

        self.assertEqual(
            result["skills"],
            ["Python", "Django"]
        )

    def test_work_format_empty_string(self):
            """Пустая строка формата работы должна давать пустой список."""
            vacancy = {
                "work_format": ""
            }

            result = get_vacancy_data(vacancy)

            self.assertEqual(result["work_format"], [])

    def test_work_format_from_conditions(self):
            """Формат работы должен извлекаться из условий вакансии."""
            vacancy = {
                "conditions": {
                    "work_format": ["Удалённо", "Гибрид"]
                }
            }

            result = get_vacancy_data(vacancy)

            self.assertEqual(
                result["work_format"],
                ["Удалённо", "Гибрид"]
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
