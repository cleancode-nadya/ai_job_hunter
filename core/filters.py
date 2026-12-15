import re
def contains_keyword(text, keyword):
    pattern = (
        r"(?<!\w)"
        + re.escape(keyword)
        + r"(?!\w)"
    )
    return re.search(pattern, text) is not None
def check_job(job):
    """
    Предварительно проверяет вакансию по названию
    и формату работы.

    Подтверждённая удалёнка — подходит.
    Неизвестный формат — передаём на подробный анализ.
    Офис и гибрид — исключаем.
    Middle — оставляем для ручной проверки.
    """

    if not isinstance(job, dict):
        job = {}

    title = str(job.get("title") or "").casefold()

    developer_keywords = [
        "python-разработчик",
        "python разработчик",
        "python developer",
        "python backend",
        "python",
        "django",
        "django rest framework",
        "drf",
        "fastapi",
        "flask",
        "backend-разработчик",
        "backend разработчик",
        "backend developer",
        "бэкенд-разработчик",
        "бэкенд разработчик",
        "бэкэнд-разработчик",
        "бэкэнд разработчик",
    ]

    # Исключаем неподходящие уровни и специальности.
    # Middle здесь намеренно отсутствует:
    # такие вакансии должны попасть на ручную проверку.
    excluded_keywords = [
        "senior",
        "сеньор",
        "lead",
        "team lead",
        "ведущий",
        "руководитель",
        "архитектор",
        "principal",
        "staff engineer",
        "qa",
        "тестировщик",
        "тестирование",
        "автоматизированному тестированию",
        "automation engineer",
        "test engineer",
        "sdet",
    ]

    seniority_keywords = [
        "senior",
        "сеньор",
        "lead",
        "team lead",
        "ведущий",
        "руководитель",
        "архитектор",
        "principal",
        "staff engineer",
    ]

    title_match = any(
        keyword in title
        for keyword in developer_keywords
    )

    excluded = any(
    contains_keyword(title, keyword)
    for keyword in excluded_keywords
)

    seniority_match = any(
    contains_keyword(title, keyword)
    for keyword in seniority_keywords
)

    # Получаем формат работы из структуры вакансии.
    conditions = job.get("conditions", {})

    if not isinstance(conditions, dict):
        conditions = {}

    work_formats = conditions.get(
        "work_format",
        job.get("work_format", [])
    )

    if isinstance(work_formats, str):
        work_formats = [work_formats]

    if not isinstance(work_formats, list):
        work_formats = []

    normalized_formats = [
        str(item).casefold()
        for item in work_formats
        if item
    ]

    has_remote = any(
        "удал" in item or "remote" in item
        for item in normalized_formats
    )

    has_hybrid = any(
        "гибрид" in item or "hybrid" in item
        for item in normalized_formats
    )

    has_office = any(
        "работодателя" in item
        or "офис" in item
        or "on-site" in item
        for item in normalized_formats
    )

    # Определяем формат работы.
    if has_hybrid or has_office:
        remote_status = "mixed_or_not_remote"

    elif has_remote:
        remote_status = "yes"

    else:
        remote_status = "unknown"

    # Строго подходящая вакансия.
    suitable = (
        title_match
        and not excluded
        and remote_status == "yes"
    )

    # Вакансия может быть передана на подробный анализ,
    # если она соответствует направлению и не исключена
    # из-за офиса или гибридного формата.
    eligible_for_analysis = (
        title_match
        and not excluded
        and remote_status in {"yes", "unknown"}
    )

    return {
        "title_match": title_match,
        "seniority_match": seniority_match,
        "remote_status": remote_status,
        "suitable": suitable,
        "eligible_for_analysis": eligible_for_analysis,
        "needs_location_check": remote_status != "yes",
    }


def filter_jobs(jobs):
    """
    Возвращает вакансии для подробного анализа.

    Подтверждённая удалёнка проходит.
    Неизвестный формат проходит на проверку.
    Офис и гибрид исключаются.
    """

    suitable_jobs = []

    for job in jobs:
        result = check_job(job)

        if result["eligible_for_analysis"]:
            suitable_jobs.append(job)

    return suitable_jobs
