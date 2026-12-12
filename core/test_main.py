
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import main


class TestMain(unittest.TestCase):

    @patch("main.save_results")
    @patch("main.print_analysis_result")
    @patch("main.analyze_vacancy")
    @patch("main.create_gigachat_client")
    @patch("main.filter_jobs")
    @patch("main.print_filter_results")
    @patch("main.get_vacancies")
    @patch("main.load_cv")
    def test_analysis_continues_after_one_vacancy_error(
        self,
        mock_load_cv,
        mock_get_vacancies,
        mock_print_filter,
        mock_filter_jobs,
        mock_create_client,
        mock_analyze,
        mock_print_result,
        mock_save,
    ):
        """Ошибка одной вакансии не должна останавливать остальные."""

        vacancies = [
            {
                "title": "Junior Python Developer",
                "company": "Компания 1",
            },
            {
                "title": "Python Backend Developer",
                "company": "Компания 2",
            },
        ]

        successful_result = {
            "title": "Python Backend Developer",
            "company": "Компания 2",
            "decision": "apply",
            "match_score": 90,
        }

        mock_load_cv.return_value = "Текст резюме"
        mock_get_vacancies.return_value = vacancies
        mock_filter_jobs.return_value = vacancies
        mock_create_client.return_value = Mock()

        mock_analyze.side_effect = [
            ValueError("Ошибка GigaChat"),
            successful_result,
        ]

        main.main()

        self.assertEqual(mock_analyze.call_count, 2)
        mock_save.assert_called_once_with([successful_result])
        mock_print_result.assert_called_once()


class TestSaveResults(unittest.TestCase):

    def test_empty_results_do_not_overwrite_existing_file(self):
        """Пустой результат не должен стирать старый файл."""

        with tempfile.TemporaryDirectory() as temp_dir:
            results_path = (
                Path(temp_dir) / "analyzed_vacancies.json"
            )

            old_results = [
                {
                    "title": "Старая вакансия",
                    "company": "Старая компания",
                }
            ]

            old_content = json.dumps(
                old_results,
                ensure_ascii=False,
                indent=4,
            )

            results_path.write_text(
                old_content,
                encoding="utf-8",
            )

            with patch("main.RESULTS_PATH", results_path):
                result = main.save_results([])

            self.assertFalse(result)

            saved_content = results_path.read_text(
                encoding="utf-8"
            )

            self.assertEqual(saved_content, old_content)

            saved_data = json.loads(saved_content)

            self.assertEqual(saved_data, old_results)


if __name__ == "__main__":
    unittest.main()
