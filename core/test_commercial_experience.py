
import unittest

from analyzer import detect_commercial_experience


class TestCommercialExperience(unittest.TestCase):

    def test_preferred_english_does_not_make_commercial_experience_desirable(self):
        data = {
            "description": (
                "Коммерческий опыт. "
                "Желательно знание английского языка."
            )
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "unknown")
        self.assertEqual(evidence, "")

    def test_python_years_do_not_make_commercial_experience_required(self):
        data = {
            "description": (
                "Коммерческий опыт. "
                "Требуется опыт Python от 3 лет."
            )
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "unknown")
        self.assertEqual(evidence, "")

    def test_conflicting_commercial_experience_requirements(self):
        data = {
            "description": (
                "Коммерческий опыт не обязателен, "
                "но требуется опыт коммерческой разработки от 2 лет."
            )
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "unknown")
        self.assertEqual(evidence, "")

    def test_required_commercial_experience(self):
        data = {
            "description": "Требуется коммерческий опыт от 2 лет."
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "required")
        self.assertTrue(evidence)

    def test_required_evidence_contains_requirement_marker(self):
        data = {
            "description": "Требуется коммерческий опыт от 2 лет."
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "required")
        self.assertIn("коммерческий опыт", evidence.lower())
        self.assertIn("требуется", evidence.lower())

    def test_preferred_commercial_experience(self):
        data = {
            "description": (
                "Опыт коммерческой разработки будет преимуществом."
            )
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "preferred")
        self.assertTrue(evidence)

    def test_preferred_evidence_contains_preference_marker(self):
        data = {
            "description": (
                "Опыт коммерческой разработки будет преимуществом."
            )
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "preferred")
        self.assertIn("коммерческой разработки", evidence.lower())
        self.assertIn("преимуществом", evidence.lower())

    def test_commercial_experience_not_required(self):
        data = {
            "description": "Коммерческий опыт не обязателен."
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "not_required")
        self.assertTrue(evidence)

    def test_not_required_evidence_contains_negation_marker(self):
        data = {
            "description": "Коммерческий опыт не обязателен."
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "not_required")
        self.assertIn("коммерческий опыт", evidence.lower())
        self.assertIn("не обязателен", evidence.lower())

    def test_lack_of_commercial_experience_is_not_obstacle(self):
        data = {
            "description": (
                "Отсутствие коммерческого опыта не является препятствием."
            )
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "not_required")
        self.assertTrue(evidence)

    def test_python_experience_is_not_commercial_experience(self):
        data = {
            "description": "Опыт Python от 3 лет."
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "unknown")
        self.assertEqual(evidence, "")

    def test_development_experience_is_not_commercial_experience(self):
        data = {
            "description": "Опыт разработки от 3 лет."
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "unknown")
        self.assertEqual(evidence, "")

    def test_commercial_experience_is_welcome(self):
        data = {
            "description": "Коммерческий опыт приветствуется."
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "preferred")
        self.assertTrue(evidence)

    def test_commercial_experience_without_clear_requirement(self):
        data = {
            "description": "Опыт коммерческой разработки от 2 лет."
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "unknown")
        self.assertEqual(evidence, "")

    def test_commercial_projects_are_explicitly_required(self):
        data = {
            "description": (
                "Обязателен опыт работы с коммерческими проектами."
            )
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "required")
        self.assertTrue(evidence)

    def test_commercial_experience_is_desirable_but_not_required(self):
        data = {
            "description": (
                "Коммерческий опыт желателен, но не обязателен."
            )
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "not_required")
        self.assertTrue(evidence)

    def test_explicit_required_overrides_preferred_mention(self):
        data = {
            "description": (
                "Коммерческий опыт приветствуется. "
                "Обязателен опыт работы с коммерческими проектами."
            )
        }

        status, evidence = detect_commercial_experience(data)

        self.assertEqual(status, "required")
        self.assertTrue(evidence)


if __name__ == "__main__":
    unittest.main(verbosity=2)
