from config import TARGET_POSITIONS, REMOTE_ONLY_PRIORITY
from playwright.sync_api import sync_playwright
from urllib.parse import quote_plus
from pathlib import Path
import json
import time
import re

def prioritize_remote_vacancies(vacancies):
    """Перемещает удалённые вакансии в начало списка."""

    def is_not_remote(vacancy):
        conditions = vacancy.get("conditions") or {}
        work_formats = conditions.get("work_format") or []

        return "Удалённо" not in work_formats

    return sorted(vacancies, key=is_not_remote)

def get_vacancies(per_page=10):
    """
    Собирает вакансии с HeadHunter по нескольким целевым должностям.

    Условия поиска:
    - Россия;
    - все форматы работы;
    - поиск по названиям целевых должностей;
    - удалённая работа имеет приоритет при сортировке.

    Возвращает список словарей с данными о вакансиях.
    """

    search_queries = TARGET_POSITIONS

    all_vacancies = []
    seen_vacancy_ids = set()
    vacancy_links = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)

        page = browser.new_page(
            locale="ru-RU",
            viewport={"width": 1440, "height": 1000},
        )

        try:
            # -------------------------------------------------
            # ШАГ 1. Ищем вакансии по всем целевым должностям
            # -------------------------------------------------

            for search_text in search_queries:
                search_url = (
                    "https://hh.ru/search/vacancy?"
                    f"text={quote_plus(search_text)}"
                    "&search_field=name"
                    "&area=113"
                    "&order_by=publication_time"
                    f"&items_on_page={per_page}"
                )

                print(f"\nИщем вакансии: {search_text}")

                try:
                    page.goto(
                        search_url,
                        wait_until="domcontentloaded",
                        timeout=60000,
                    )

                    page.wait_for_timeout(2000)

                    links = page.locator(
                        '[data-qa="vacancy-serp__vacancy"] '
                        '[data-qa="serp-item__title"]'
                    ).evaluate_all(
                        "(elements) => elements.map(el => el.href)"
                    )

                    print(f"Найдено ссылок: {len(links)}")

                    for link in links:
                        match = re.search(r"/vacancy/(\d+)", link)

                        if not match:
                            continue

                        vacancy_id = match.group(1)

                        if vacancy_id in seen_vacancy_ids:
                            continue

                        seen_vacancy_ids.add(vacancy_id)
                        vacancy_links.append(link)

                except Exception as error:
                    print(
                        f"Ошибка поиска по запросу "
                        f"'{search_text}': {error}"
                    )

            print(
                f"\nВсего уникальных вакансий найдено: "
                f"{len(vacancy_links)}"
            )

            # -------------------------------------------------
            # ШАГ 2. Загружаем подробности каждой вакансии
            # -------------------------------------------------

            for index, link in enumerate(vacancy_links, start=1):
                print(
                    f"\n[{index}/{len(vacancy_links)}] "
                    f"Загружаем: {link}"
                )

                try:
                    page.goto(
                        link,
                        wait_until="domcontentloaded",
                        timeout=60000,
                    )

                    page.wait_for_timeout(1500)

                    vacancy = page.evaluate("""
                        () => {
                            const getText = (selector) => {
                                const element =
                                    document.querySelector(selector);

                                return element
                                    ? element.innerText.trim()
                                    : "";
                            };

                            const getHref = (selector) => {
                                const element =
                                    document.querySelector(selector);

                                if (!element) {
                                    return "";
                                }

                                if (element.href) {
                                    return element.href;
                                }

                                const link = element.querySelector("a");

                                return link ? link.href : "";
                            };

                            // Основная информация
                            const title = getText(
                                '[data-qa="vacancy-title"]'
                            );

                            const company = getText(
                                '[data-qa="vacancy-company-name"]'
                            );

                            const companyUrl = getHref(
                                '[data-qa="vacancy-company-name"]'
                            );

                            const description = getText(
                                '[data-qa="vacancy-description"]'
                            );

                            // ID работодателя из ссылки HH.ru
                            let employerId = "";

                            if (companyUrl) {
                                const employerMatch =
                                    companyUrl.match(/\\/employer\\/(\\d+)/);

                                if (employerMatch) {
                                    employerId = employerMatch[1];
                                }
                            }

                            // Местоположение, указанное в вакансии.
                            // Это не обязательно юридический адрес компании.
                            const vacancyLocation =
                                getText(
                                    '[data-qa="vacancy-view-location"]'
                                ) ||
                                getText(
                                    '[data-qa="vacancy-view-raw-address"]'
                                );

                            // Навыки
                            const skills = Array.from(
                                document.querySelectorAll(
                                    '[data-qa="skills-element"]'
                                )
                            ).map(el => el.innerText.trim());

                            // Условия вакансии
                            const employment = getText(
                                '[data-qa="common-employment-text"]'
                            );

                            const schedule = getText(
                                '[data-qa="work-schedule-by-days-text"]'
                            );

                            const experience = getText(
                                '[data-qa="vacancy-experience"]'
                            );

                            const workingHours = getText(
                                '[data-qa="working-hours-text"]'
                            );

                            const workFormatText = getText(
                                '[data-qa="work-formats-text"]'
                            );

                            // Приводим формат работы к единому виду
                            const workFormat = [];
                            const normalizedFormat =
                                workFormatText.toLowerCase();

                            if (/удал[её]нн/.test(normalizedFormat)) {
                                workFormat.push("Удалённо");
                            }

                            if (/гибрид/.test(normalizedFormat)) {
                                workFormat.push("Гибрид");
                            }

                            if (
                                /на месте работодателя|офисный формат|в офисе/
                                .test(normalizedFormat)
                            ) {
                                workFormat.push(
                                    "На месте работодателя"
                                );
                            }

                            const conditions = {
                                employment: employment,
                                schedule: schedule,
                                experience: experience,
                                working_hours: workingHours,
                                work_format: workFormat
                            };

                            return {
                                title,
                                company,
                                company_url: companyUrl,
                                employer_id: employerId,
                                vacancy_location: vacancyLocation,
                                description,
                                skills,
                                conditions
                            };
                        }
                    """)

                    vacancy["link"] = link

                    # Не сохраняем пустые страницы
                    if not vacancy["title"] and not vacancy["description"]:
                        print("Вакансия не содержит основных данных.")
                        continue

                    all_vacancies.append(vacancy)

                    print(f"Должность: {vacancy['title']}")
                    print(f"Компания: {vacancy['company']}")
                    print(
                        f"Страница компании: "
                        f"{vacancy['company_url'] or 'не найдена'}"
                    )
                    print(
                        f"ID работодателя: "
                        f"{vacancy['employer_id'] or 'не найден'}"
                    )
                    print(
                        f"Местоположение вакансии: "
                        f"{vacancy['vacancy_location'] or 'не указано'}"
                    )

                    print(
                        f"Описание: "
                        f"{len(vacancy['description'])} символов"
                    )

                    print(
                        f"Навыков найдено: "
                        f"{len(vacancy['skills'])}"
                    )

                    print(
                        f"Занятость: "
                        f"{vacancy['conditions']['employment']}"
                    )

                    print(
                        f"График: "
                        f"{vacancy['conditions']['schedule']}"
                    )

                    print(
                        f"Рабочие часы: "
                        f"{vacancy['conditions']['working_hours']}"
                    )

                    print(
                        f"Формат работы: "
                        f"{vacancy['conditions']['work_format']}"
                    )

                    time.sleep(1.5)

                except Exception as error:
                    print(f"Ошибка загрузки вакансии: {error}")
                    continue

        finally:
            browser.close()

    # -------------------------------------------------
    # ПРИОРИТЕТ УДАЛЁННЫХ ВАКАНСИЙ
    # -------------------------------------------------

    if REMOTE_ONLY_PRIORITY:
        all_vacancies = prioritize_remote_vacancies(all_vacancies)

        print("\nУдалённые вакансии перемещены в начало списка.")

    # -------------------------------------------------
    # ШАГ 3. Сохраняем результат в JSON
    # -------------------------------------------------

    project_root = Path(__file__).resolve().parent.parent
    output_file = project_root / "vacancies.json"

    # Не перезаписываем существующий файл пустым результатом.
    if all_vacancies:
        with open(output_file, "w", encoding="utf-8") as file:
            json.dump(
                all_vacancies,
                file,
                ensure_ascii=False,
                indent=4,
            )

        print(f"\nФайл сохранён: {output_file}")

    else:
        print(
            "\nВакансии не собраны. "
            "Существующий vacancies.json не изменён."
        )

    print("\n" + "=" * 50)
    print("СБОР ВАКАНСИЙ ЗАВЕРШЁН")
    print("=" * 50)

    print(f"Найдено уникальных ссылок: {len(vacancy_links)}")
    print(f"Успешно собрано вакансий: {len(all_vacancies)}")

    return all_vacancies


if __name__ == "__main__":
    get_vacancies()
