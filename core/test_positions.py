
from analyzer import check_position


tests = [
    # Подходящие Python Backend-вакансии
    (
        "Junior Python Developer",
        "Разработка на Python",
        "yes",
    ),
    (
        "Python Backend Developer",
        "Django, DRF, PostgreSQL",
        "yes",
    ),
    (
        "Django Developer",
        "Python, Django, REST API",
        "yes",
    ),
    (
        "Junior Backend-разработчик (Python/Django)",
        "Разработка backend на Python и Django",
        "yes",
    ),

    # Fullstack — оставляем на ручную проверку
    (
        "Junior Fullstack-разработчик (Python/Django + фронтенд)",
        "Разработка на Python, Django, HTML, CSS и JavaScript",
        "review",
    ),
    (
        "Fullstack Python Developer",
        "Python, Django, React",
        "review",
    ),

    # Frontend с второстепенным Python — исключаем
    (
        "Fullstack-разработчик (ядро React + Flutter, работа с Django)",
        "Основная работа: React и Flutter. Django используется командой backend",
        "no",
    ),

    # Уровни Middle и Senior
    (
        "Middle Python Developer",
        "Разработка на Python",
        "review",
    ),
    (
        "Senior Python Developer",
        "Разработка на Python",
        "senior",
    ),

    # Неподходящие специализации
    (
        "Java-разработчик",
        "В описании требуется знание Python",
        "no",
    ),
    (
        "QA Engineer",
        "Автоматизация тестирования на Python",
        "no",
    ),
    (
        "Системный администратор",
        "Работа с Python-скриптами",
        "no",
    ),
]


def main():
    passed = 0

    for title, description, expected in tests:
        status, reason = check_position(title, description)

        is_correct = status == expected

        if is_correct:
            passed += 1
            result = "OK"
        else:
            result = "ОШИБКА"

        print(f"\nВакансия: {title}")
        print(f"Ожидалось: {expected}")
        print(f"Получено: {status}")
        print(f"Результат: {result}")

        if reason:
            print(f"Причина: {reason}")

    print(f"\nПройдено: {passed} из {len(tests)}")

    if passed != len(tests):
        print("Есть несовпадения. Пока ничего не исправляем.")


if __name__ == "__main__":
    main()
