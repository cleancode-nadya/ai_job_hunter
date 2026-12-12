
import unittest
from analyzer import determine_decision


class TestVacancyDecisions(unittest.TestCase):

    def setUp(self):
        self.result = {
            "match_score": 95,
            "remote_status": "yes",
            "remote_from_russia": "yes",
            "employment_type": "full",
            "work_schedule": "full_day",
            "employer_in_russia": "yes",
            "commercial_experience": "not_required",
        }

    def test_junior_can_be_accepted(self):
        self.assertEqual(
            determine_decision(self.result, "yes"),
            "apply"
        )

    def test_middle_requires_review(self):
        self.assertEqual(
            determine_decision(self.result, "review"),
            "review"
        )

    def test_senior_must_be_rejected(self):
        self.assertEqual(
            determine_decision(self.result, "senior"),
            "skip"
        )

    def test_wrong_position_must_be_rejected(self):
        self.assertEqual(
            determine_decision(self.result, "no"),
            "skip"
        )

    def test_preferred_experience_requires_review(self):
        self.result["commercial_experience"] = "preferred"
        self.assertEqual(
            determine_decision(self.result, "yes"),
            "review"
        )

    def test_required_experience_must_be_rejected(self):
        self.result["commercial_experience"] = "required"
        self.assertEqual(
            determine_decision(self.result, "yes"),
            "skip"
        )

    def test_unknown_remote_status_requires_review(self):
        self.result["remote_status"] = "unknown"
        self.assertEqual(
            determine_decision(self.result, "yes"),
            "review"
        )

    def test_office_work_must_be_rejected(self):
        self.result["remote_status"] = "no"
        self.assertEqual(
            determine_decision(self.result, "yes"),
            "skip"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
