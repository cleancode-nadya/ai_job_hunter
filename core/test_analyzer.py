
from pathlib import Path

from analyzer import create_gigachat_client, analyze_vacancy


def main():
    BASE_DIR = Path(__file__).resolve().parent.parent

    cv_path = BASE_DIR / "cv.txt"

    if not cv_path.exists():
        raise FileNotFoundError("Файл cv.txt не найден!")

    with open(cv_path, "r", encoding="utf-8") as file:
        cv_text = file.read()

    # Тестовая вакансия с явно указанными условиями
    test_vacancy = {
        "title": "Junior Python Developer",
        "company": "Тестовая компания",

        "skills": [
            "Python",
            "Django",
            "PostgreSQL",
            "REST API",
            "Git",
        ],

        "conditions": {
            "employment": "Полная занятость",
            "schedule": "Полный день",
            "experience": "Без опыта",
            "working_hours": "Полный рабочий день",
        },

        "work_format": [
            "Удалённо",
        ],

        "description": """
        Ищем Junior Python Developer.

        Компания официально работает и нанимает
        сотрудников в России.

        Требования:
        - Python
        - Django
        - PostgreSQL
        - REST API
        - Git

        Опыт коммерческой разработки не обязателен.
        Готовы рассматривать кандидатов без коммерческого опыта.

        Формат работы: полностью удалённая работа.
        Работа из России разрешена.
        Тип занятости: полная занятость.
        График: полный рабочий день.
        """,

        "link": "https://example.com/test-vacancy",
    }

    print("Подключаемся к GigaChat...")

    with create_gigachat_client() as client:

        print("Анализируем тестовую вакансию...")

        result = analyze_vacancy(
            cv_text=cv_text,
            vacancy=test_vacancy,
            client=client,
        )

    print("\n" + "=" * 55)
    print("РЕЗУЛЬТАТ АНАЛИЗА ВАКАНСИИ")
    print("=" * 55)

    print("\nИНФОРМАЦИЯ:")
    print("Должность:", result["title"])
    print("Компания:", result["company"])
    print("Ссылка:", result["link"])

    print("\nОЦЕНКА:")
    print("Соответствие резюме:", result["match_score"], "/ 100")
    print("Решение:", result["decision"])

    print("\nУСЛОВИЯ РАБОТЫ:")
    print("Удалённая работа:", result["remote_status"])
    print("Работа из России:", result["remote_from_russia"])
    print("Тип занятости:", result["employment_type"])
    print("Рабочий график:", result["work_schedule"])
    print("Компания работает в России:", result["employer_in_russia"])
    print("Коммерческий опыт:", result["commercial_experience"])

    print("\nПОДТВЕРЖДЕНИЯ:")

    evidence_fields = {
        "Удалённая работа": "remote_evidence",
        "Работа из России": "remote_from_russia_evidence",
        "Тип занятости": "employment_type_evidence",
        "Рабочий график": "work_schedule_evidence",
        "Деятельность компании в России": "employer_evidence",
        "Коммерческий опыт": "commercial_experience_evidence",
    }

    for label, field in evidence_fields.items():
        print(f"{label}: {result[field] or 'Не указано'}")

    print("\nПРИЧИНА РЕШЕНИЯ:")
    print(result["reason"])

    print("\nНЕДОСТАЮЩИЕ НАВЫКИ:")
    if result["missing_skills"]:
        for skill in result["missing_skills"]:
            print("-", skill)
    else:
        print("Нет")

    print("\nЗАМЕЧАНИЯ ПО ОПЫТУ:")
    if result["experience_concerns"]:
        for concern in result["experience_concerns"]:
            print("-", concern)
    else:
        print("Нет")

    print("\n" + "=" * 55)


if __name__ == "__main__":
    main()
