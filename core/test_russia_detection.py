
import unittest

from analyzer import (
    detect_employer_in_russia,
    detect_remote_from_russia,
)


class TestEmployerInRussia(unittest.TestCase):

    def test_explicit_employment_in_russia(self):
        data = {
            "company": "",
            "description": "Официальное трудоустройство в России.",
        }

        status, evidence = detect_employer_in_russia(data)

        self.assertEqual(status, "yes")
        self.assertTrue(evidence)

    def test_explicit_no_employment_in_russia(self):
        data = {
            "company": "",
            "description": "Не трудоустраиваем сотрудников в РФ.",
        }

        status, evidence = detect_employer_in_russia(data)

        self.assertEqual(status, "no")
        self.assertTrue(evidence)

    def test_unknown_employment_status(self):
        data = {
            "company": "ООО Ромашка",
            "description": "Ищем Python-разработчика.",
        }

        status, evidence = detect_employer_in_russia(data)

        self.assertEqual(status, "unknown")
        self.assertEqual(evidence, "")


class TestRemoteFromRussia(unittest.TestCase):

    def test_work_from_russia_allowed(self):
        data = {
            "description": "Можно работать из России.",
        }

        status, evidence = detect_remote_from_russia(data)

        self.assertEqual(status, "yes")
        self.assertTrue(evidence)

    def test_work_from_russia_forbidden(self):
        data = {
            "description": "Работа из России запрещена.",
        }

        status, evidence = detect_remote_from_russia(data)

        self.assertEqual(status, "no")
        self.assertTrue(evidence)

    def test_remote_without_country_confirmation(self):
        data = {
            "description": "Полностью удалённая работа.",
        }

        status, evidence = detect_remote_from_russia(data)

        self.assertEqual(status, "unknown")
        self.assertEqual(evidence, "")

    def test_negative_evidence_has_priority(self):
        data = {
            "description": (
                "Можно работать из России. "
                "Кандидаты из России не рассматриваются."
            ),
        }

        status, evidence = detect_remote_from_russia(data)

        self.assertEqual(status, "no")
        self.assertTrue(evidence)


if __name__ == "__main__":
    unittest.main(verbosity=2)
