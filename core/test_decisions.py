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
            "timezone_compatibility": "compatible",
            "timezone_evidence": "",
        }

    def test_unknown_russia_location_requires_review(self):
        self.result["remote_from_russia"] = "unknown"

        self.assertEqual(
            determine_decision(self.result, "yes"),
            "review"
        )

    def test_unknown_employer_status_requires_review(self):
        self.result["employer_in_russia"] = "unknown"

        self.assertEqual(
            determine_decision(self.result, "yes"),
            "review"
        )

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

    def test_senior_is_rejected(self):
        self.assertEqual(
            determine_decision(self.result, "senior"),
            "skip"
        )

    def test_wrong_position_is_rejected(self):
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

    def test_required_experience_is_rejected(self):
        self.result["commercial_experience"] = "required"

        self.assertEqual(
            determine_decision(self.result, "yes"),
            "skip"
        )

    def test_unknown_remote_requires_review(self):
        self.result["remote_status"] = "unknown"

        self.assertEqual(
            determine_decision(self.result, "yes"),
            "review"
        )

    def test_office_work_is_rejected(self):
        self.result["remote_status"] = "no"

        self.assertEqual(
            determine_decision(self.result, "yes"),
            "skip"
        )

    def test_score_between_thresholds_requires_review(self):
        self.result["match_score"] = 75

        self.assertEqual(
            determine_decision(self.result, "yes"),
            "review"
        )


if __name__ == "__main__":
    unittest.main()
