
import json
from pathlib import Path

from sources.hh import get_vacancies
from core.filters import filter_jobs, check_job
from core.analyzer import (
    create_gigachat_client,
    analyze_vacancy,
)


# Папка проекта
BASE_DIR = Path(__file__).resolve().parent

# Файл с резюме
CV_PATH = BASE_DIR / "cv.txt"

# Файл с результатами анализа
RESULTS_PATH = (
    BASE_DIR
    / "core"
    / "analyzed_vacancies.json"
)


def load_cv():
    """
    Загружает резюме кандидата.
    """

    if not CV_PATH.exists():
        raise FileNotFoundError(
            f"Не найден файл резюме: {CV_PATH}"
        )

    with open(CV_PATH, "r", encoding="utf-8") as file:
        cv_text = file.read().strip()

    if not cv_text:
        raise ValueError("Файл cv.txt пустой")

    return cv_text


def print_filter_results(vacancies):
    """
    Показывает результат предварительной фильтрации.
    """

    print("\nПРЕДВАРИТЕЛЬНАЯ ФИЛЬТРАЦИЯ")
    print("-" * 55)

    for index, vacancy in enumerate(vacancies, start=1):
        result = check_job(vacancy)

        status = (
            "ПОДХОДИТ"
            if result["suitable"]
            else "ИСКЛЮЧЕНА"
        )

        print(f"\n{index}. {vacancy.get('title', 'Без названия')}")
        print(f"Компания: {vacancy.get('company', 'Не указана')}")
        print(f"Название соответствует: {result['title_match']}")
        print(f"Исключающие признаки: {result['seniority_match']}")
        print(f"Удалённая работа: {result['remote_status']}")
        print(f"Результат: {status}")


def save_results(analyzed_vacancies):
    """
    Сохраняет результаты, только если есть успешный анализ.

    Если анализ не удался ни для одной вакансии,
    существующий файл остаётся без изменений.
    """

    if not analyzed_vacancies:
        print(
            "\nНе удалось проанализировать ни одной вакансии."
        )
        print(
            "Файл analyzed_vacancies.json не изменён."
        )
        return False

    RESULTS_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        RESULTS_PATH,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            analyzed_vacancies,
            file,
            ensure_ascii=False,
            indent=4
        )

    print(f"\nРезультаты сохранены: {RESULTS_PATH}")

    return True


def print_analysis_result(result, index, total):
    """
    Выводит результат анализа одной вакансии.
    """

    print("\n" + "=" * 60)
    print(f"АНАЛИЗ ВАКАНСИИ {index}/{total}")
    print("=" * 60)

    print(f"Должность: {result.get('title', 'Не указана')}")
    print(f"Компания: {result.get('company', 'Не указана')}")
    print(f"Ссылка: {result.get('link', 'Не указана')}")

    print("\nОЦЕНКА:")
    print(f"Соответствие: {result.get('match_score', 0)} / 100")
    print(f"Решение: {result.get('decision', 'unknown')}")

    print("\nУСЛОВИЯ РАБОТЫ:")

    conditions = [
        ("Удалённая работа", "remote_status"),
        ("Работа из России", "remote_from_russia"),
        ("Тип занятости", "employment_type"),
        ("Рабочий график", "work_schedule"),
        ("Компания работает в России", "employer_in_russia"),
        ("Коммерческий опыт", "commercial_experience"),
    ]

    for label, field in conditions:
        print(f"{label}: {result.get(field, 'unknown')}")

    print("\nПОДТВЕРЖДЕНИЯ:")

    evidence_fields = [
        ("Удалённая работа", "remote_evidence"),
        ("Работа из России", "remote_from_russia_evidence"),
        ("Тип занятости", "employment_type_evidence"),
        ("Рабочий график", "work_schedule_evidence"),
        ("Деятельность компании в России", "employer_evidence"),
        ("Коммерческий опыт", "commercial_experience_evidence"),
    ]

    for label, field in evidence_fields:
        evidence = result.get(field, "")
        print(f"{label}: {evidence or 'Не подтверждено'}")

    print("\nПРИЧИНА РЕШЕНИЯ:")
    print(result.get("reason") or "Причина не указана")

    print("\nНЕДОСТАЮЩИЕ НАВЫКИ:")
    missing_skills = result.get("missing_skills", [])

    if missing_skills:
        for skill in missing_skills:
            print(f"- {skill}")
    else:
        print("Нет")

    print("\nЗАМЕЧАНИЯ ПО ОПЫТУ:")
    experience_concerns = result.get(
        "experience_concerns",
        []
    )

    if experience_concerns:
        for concern in experience_concerns:
            print(f"- {concern}")
    else:
        print("Нет")


def main():
    """
    Основной сценарий AI Job Hunter.
    """

    print("AI JOB HUNTER")
    print("Поиск вакансий на HeadHunter")
    print("-" * 55)

    # Шаг 1. Загружаем резюме
    try:
        cv_text = load_cv()
        print("Резюме успешно загружено.")

    except (FileNotFoundError, ValueError) as error:
        print(f"Ошибка загрузки резюме: {error}")
        return

    # Шаг 2. Получаем вакансии
    try:
        vacancies = get_vacancies(
            per_page=10
        )

    except Exception as error:
        print(f"Ошибка получения вакансий: {error}")
        return

    if not vacancies:
        print("Вакансии не найдены.")
        return

    print(f"\nВсего собрано вакансий: {len(vacancies)}")

    # Шаг 3. Показываем результаты фильтрации
    print_filter_results(vacancies)

    # Шаг 4. Оставляем подходящие вакансии
    suitable_vacancies = filter_jobs(vacancies)

    print("\n" + "-" * 55)
    print(
        f"После предварительной фильтрации: "
        f"{len(suitable_vacancies)}"
    )

    if not suitable_vacancies:
        print("Подходящих вакансий нет.")
        print("AI-анализ не запускается.")
        return

    # Шаг 5. Подключаем GigaChat
    try:
        print("\nПодключаемся к GigaChat...")
        client = create_gigachat_client()
        print("Подключение успешно.")

    except Exception as error:
        print(f"Ошибка подключения к GigaChat: {error}")
        return

    # Шаг 6. Анализируем вакансии
    analyzed_vacancies = []

    decisions = {
        "apply": 0,
        "review": 0,
        "skip": 0,
    }

    print("\nНАЧИНАЕМ AI-АНАЛИЗ")
    print("-" * 55)

    total = len(suitable_vacancies)

    for index, vacancy in enumerate(
        suitable_vacancies,
        start=1
    ):
        title = vacancy.get("title", "Без названия")
        company = vacancy.get("company", "Не указана")

        print(f"\n[{index}/{total}] {title}")
        print(f"Компания: {company}")

        try:
            result = analyze_vacancy(
                client=client,
                vacancy=vacancy,
                cv_text=cv_text
            )

            # Проверяем результат анализа
            if not isinstance(result, dict) or not result:
                raise ValueError(
                    "Анализатор вернул пустой "
                    "или некорректный результат"
                )

            # Проверяем решение
            decision = result.get("decision", "review")

            if decision not in decisions:
                decision = "review"
                result["decision"] = decision

            # Сохраняем только проверенный результат
            analyzed_vacancies.append(result)
            decisions[decision] += 1

            print_analysis_result(
                result=result,
                index=index,
                total=total
            )

        except Exception as error:
            print(f"Ошибка анализа вакансии: {error}")
            continue

    # Шаг 7. Сохраняем результаты
    saved = save_results(analyzed_vacancies)

    # Шаг 8. Итоговая статистика
    print("\n" + "=" * 60)
    print("ИТОГИ РАБОТЫ AI JOB HUNTER")
    print("=" * 60)

    print(f"Собрано вакансий: {len(vacancies)}")
    print(f"Подошло после фильтрации: {len(suitable_vacancies)}")
    print(f"Успешно проанализировано: {len(analyzed_vacancies)}")

    print("\nРЕШЕНИЯ:")

    print(f"Можно рассмотреть для отклика: {decisions['apply']}")
    print(f"Нужна ручная проверка: {decisions['review']}")
    print(f"Не подходит: {decisions['skip']}")

    failed_count = total - len(analyzed_vacancies)

    print(f"Ошибок анализа: {failed_count}")

    if saved:
        print("Новые результаты успешно сохранены.")
    else:
        print("Новые результаты не сохранены.")

    print("\nРабота AI Job Hunter завершена.")


if __name__ == "__main__":
    main()
