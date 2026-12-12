
import unittest

from analyzer import determine_employment_type


class TestDetermineEmploymentType(unittest.TestCase):

    def check_employment(self, employment, expected):
        data = {
            "conditions": {
                "employment": employment
            }
        }

        result, evidence = determine_employment_type(data)

        self.assertEqual(result, expected)
        if employment:
            self.assertEqual(evidence, employment)

    def test_full_employment(self):
        self.check_employment(
            "Тип занятости\nПолная занятость",
            "full"
        )

    def test_part_time_employment(self):
        self.check_employment(
            "Тип занятости\nЧастичная занятость",
            "part"
        )

    def test_side_job(self):
        self.check_employment(
            "Тип занятости\nПодработка",
            "part"
        )

    def test_project_work(self):
        self.check_employment(
            "Тип занятости\nПроект или разовое задание",
            "project"
        )

    def test_project_and_side_job(self):
        self.check_employment(
            "Тип занятости\nПроект или разовое задание · Подработка",
            "project"
        )

    def test_unknown_employment(self):
        self.check_employment("", "unknown")


if __name__ == "__main__":
    unittest.main()
