import math
import json
import os
import re
from pathlib import Path

from config import AUTO_APPLY_SCORE, REVIEW_SCORE
from json_repair import repair_json
from dotenv import load_dotenv
from gigachat import GigaChat


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# Челябинск UTC+5; Владивосток UTC+10.
CANDIDATE_UTC_OFFSET = 5
VLADIVOSTOK_UTC_OFFSET = 10


# ============================================================
# GIGACHAT
# ============================================================

def create_gigachat_client():
    """Создаёт подключение к GigaChat."""
    auth_key = os.getenv("GIGACHAT_AUTH_KEY")

    if not auth_key:
        raise ValueError("Не найден GIGACHAT_AUTH_KEY в файле .env")

    certificate_path = (
        BASE_DIR / "certs" / "russian_trusted_root_ca_pem.crt"
    )

    if not certificate_path.exists():
        raise FileNotFoundError(
            f"Не найден сертификат: {certificate_path}"
        )

    return GigaChat(
        credentials=auth_key,
        scope="GIGACHAT_API_PERS",
        model="GigaChat-2",
        ca_bundle_file=str(certificate_path),
        verify_ssl_certs=True,
    )


# ============================================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ============================================================

def normalize_text(text):
    """Нормализует текст для проверок."""
    return re.sub(r"\s+", " ", str(text)).strip().casefold()


def get_vacancy_data(vacancy):
    """Получает и нормализует структурированные данные вакансии."""
    if not isinstance(vacancy, dict):
        vacancy = {}

    title = vacancy.get("title") or "Не указано"
    company = vacancy.get("company") or "Не указана"
    description = vacancy.get("description") or ""
    link = vacancy.get("link") or ""
    skills = vacancy.get("skills", [])
    conditions = vacancy.get("conditions", {})

    if isinstance(skills, list):
        skills = [
            skill.strip()
            for skill in skills
            if isinstance(skill, str) and skill.strip()
        ]
    else:
        skills = []

    if not isinstance(conditions, dict):
        conditions = {}

    work_format = conditions.get(
        "work_format",
        vacancy.get("work_format", [])
    )

    if not isinstance(work_format, list):
        work_format = [str(work_format)] if work_format else []

    return {
        "title": str(title),
        "company": str(company),
        "description": str(description),
        "link": str(link),
        "skills": skills,
        "conditions": conditions,
        "work_format": work_format,
    }


def format_structured_data(data):
    """Формирует текст со структурированными данными вакансии."""
    return f"""
Навыки из карточки вакансии:
{json.dumps(data["skills"], ensure_ascii=False)}

Условия из карточки вакансии:
{json.dumps(data["conditions"], ensure_ascii=False)}

Форматы работы:
{json.dumps(data["work_format"], ensure_ascii=False)}
"""


# ============================================================
# ЗАНЯТОСТЬ И ГРАФИК
# ============================================================

def determine_employment_type(data):
    """Определяет тип занятости по структурированным условиям."""
    conditions = data.get("conditions", {})

    if not isinstance(conditions, dict):
        return "unknown", ""

    evidence = str(conditions.get("employment") or "")
    text = normalize_text(evidence)

    if not text:
        return "unknown", ""

    project_patterns = [
        r"\bпроект\b",
        r"проектн\w*",
        r"разов\w*\s+(?:работ\w*|задан\w*)",
        r"\bfreelance\b",
        r"\bfreelancer\b",
    ]

    if any(re.search(pattern, text) for pattern in project_patterns):
        return "project", evidence

    part_patterns = [
        r"частичн\w*\s+занятост\w*",
        r"непол\w*\s+занятост\w*",
        r"\bподработк\w*",
        r"\bpart[- ]time\b",
        r"неполный\s+рабочий\s+день",
    ]

    if any(re.search(pattern, text) for pattern in part_patterns):
        return "part", evidence

    full_patterns = [
        r"полная\s+занятость",
        r"полный\s+рабочий\s+день",
        r"\bfull[- ]time\b",
    ]

    if any(re.search(pattern, text) for pattern in full_patterns):
        return "full", evidence

    return "unknown", evidence


def determine_work_schedule(data):
    """Определяет график по расписанию и рабочим часам."""
    conditions = data.get("conditions", {})

    if not isinstance(conditions, dict):
        return "unknown", ""

    schedule = str(conditions.get("schedule") or "")
    working_hours = str(conditions.get("working_hours") or "")

    parts = [
        value for value in (schedule, working_hours)
        if value.strip()
    ]

    if not parts:
        return "unknown", ""

    evidence = "; ".join(parts)
    text = normalize_text(evidence)

    if re.search(
        r"сменн\w*\s+график|"
        r"\b2\s*/\s*2\b|"
        r"\b3\s*/\s*3\b|"
        r"\bсутки\s*/\s*трое\b",
        text,
    ):
        return "shift", evidence

    if re.search(
        r"неполный\s+день|"
        r"частичн\w*\s+день|"
        r"part[- ]time|"
        r"\b4\s+час\w*\b|"
        r"\b5\s+час\w*\b",
        text,
    ):
        return "part_day", evidence

    if re.search(
        r"\b5\s*/\s*2\b|"
        r"полный\s+рабочий\s+день|"
        r"\b8\s+час\w*\b",
        text,
    ):
        return "full_day", evidence

    if re.search(
        r"свободн\w*\s+график|"
        r"гибк\w*\s+график|"
        r"по\s+договор[её]нност\w*",
        text,
    ):
        return "flexible", evidence

    # Например, 6/1 не принимается за стандартный график автоматически.
    return "unknown", evidence


# ============================================================
# РОССИЙСКИЙ РАБОТОДАТЕЛЬ
# ============================================================

def detect_employer_in_russia(data):
    """
    Ищет явное подтверждение официального трудоустройства в России.

    ООО, ИП, АО и другие организационные формы сами по себе
    не доказывают, что работодатель нанимает кандидатов в России.

    НПД — налоговый режим, а не организационно-правовая форма.
    """
    description = normalize_text(data.get("description", ""))
    company = normalize_text(data.get("company", ""))

    text = f"{company} {description}"

    negative_patterns = [
        r"трудоустройств\w*.{0,80}(?:только\s+)?за\s+пределами\s+россии",
        r"оформлени\w*.{0,80}только\s+за\s+рубежом",
        r"не\s+оформляем\s+сотрудник\w*.{0,80}(?:в\s+россии|в\s+рф)",
        r"не\s+трудоустраива\w*.{0,80}(?:в\s+россии|в\s+рф)",
        r"работа\s+только\s+через\s+иностранн\w*\s+юрлицо",
        r"только\s+иностранн\w*\s+контракт",
    ]

    positive_patterns = [
        r"официальн\w*\s+трудоустройств\w*.{0,80}(?:в\s+россии|в\s+рф)",
        r"трудоустройств\w*.{0,80}(?:в\s+россии|в\s+рф)",
        r"оформлени\w*.{0,80}(?:по\s+тк\s+рф|в\s+соответствии\s+с\s+тк\s+рф)",
        r"трудовой\s+договор.{0,100}(?:росси\w*|рф)",
        r"оформление\s+по\s+трудовому\s+договору\s+в\s+россии",
        r"официальное\s+оформление\s+в\s+россии",
        r"оформление\s+сотрудников\s+в\s+россии",
        r"нанимаем\s+сотрудников\s+в\s+россии",
        r"принимаем\s+на\s+работу\s+в\s+россии",
    ]

    for pattern in negative_patterns:
        match = re.search(pattern, text)

        if match:
            return "no", match.group(0)

    for pattern in positive_patterns:
        match = re.search(pattern, text)

        if match:
            return "yes", match.group(0)

    # Не делаем вывод по ООО, ИП, АО, названию компании или стране HQ.
    return "unknown", ""


# ============================================================
# ВОЗМОЖНОСТЬ РАБОТАТЬ ИЗ РОССИИ
# ============================================================


def detect_remote_from_russia(data):
    """
    Проверяет явные ограничения или разрешения на работу из России.

    Одного слова «удалённо» недостаточно для положительного вывода.
    """

    text = normalize_text(data.get("description", ""))

    negative_patterns = [
        r"кандидат\w*\s+из\s+россии\s+не\s+рассматрива\w*",
        r"не\s+рассматрива\w*.{0,80}(?:росси\w*|рф)",
        r"работа\s+из\s+россии.{0,60}"
        r"(?:не\s+доступн\w*|не\s+предусмотрен\w*|"
        r"запрещен\w*|невозможн\w*)",

        r"работа\s+из\s+рф.{0,60}"
        r"(?:не\s+доступн\w*|не\s+предусмотрен\w*|"
        r"запрещен\w*|невозможн\w*)",

        r"только\s+для\s+кандидат\w*\s+из\s+(?!росси\w*|рф)",
    ]

    positive_patterns = [
        r"работа\s+из\s+любой\s+точки\s+россии",
        r"можно\s+работать\s+из\s+россии",
        r"работа\s+по\s+всей\s+россии",
        r"кандидат\w*\s+из\s+россии\s+рассматрива\w*",
        r"кандидат\w*\s+из\s+рф\s+рассматрива\w*",
        r"работа\s+на\s+территории\s+россии",
        r"удал[её]нно\s+по\s+россии",
    ]

    for pattern in negative_patterns:
        match = re.search(pattern, text)

        if match:
            return "no", match.group(0)

    for pattern in positive_patterns:
        match = re.search(pattern, text)

        if match:
            return "yes", match.group(0)

    return "unknown", ""


# ============================================================
# ЗАПРОС И ПРОВЕРКА JSON
# ============================================================


def request_analysis_json(client, prompt):
    """Запрашивает у GigaChat JSON и проверяет обязательные поля."""

    required_fields = [
        "match_score",
        "remote_status",
        "remote_from_russia",
        "employment_type",
        "work_schedule",
        "employer_in_russia",
        "commercial_experience",
        "reason",
        "remote_evidence",
        "remote_from_russia_evidence",
        "employment_type_evidence",
        "work_schedule_evidence",
        "employer_evidence",
        "commercial_experience_evidence",
    ]

    optional_list_fields = [
        "missing_skills",
        "experience_concerns",
    ]

    for attempt in range(2):
        try:
            response = client.chat({
                "messages": [
                    {"role": "user", "content": prompt}
                ]
            })

            response_text = response.choices[0].message.content

            if (
                not isinstance(response_text, str)
                or not response_text.strip()
            ):
                raise ValueError("GigaChat вернул пустой ответ.")

            start = response_text.find("{")
            end = response_text.rfind("}")

            if start == -1 or end == -1 or end <= start:
                raise ValueError(
                    "В ответе GigaChat не найден JSON-объект."
                )

            json_text = response_text[start:end + 1]

            try:
                result = json.loads(json_text)
            except json.JSONDecodeError:
                print("Предупреждение: исправляем структуру JSON...")
                result = json.loads(
                    repair_json(json_text, return_objects=False)
                )

            if not isinstance(result, dict):
                raise ValueError(
                    "JSON от GigaChat не является объектом."
                )

            missing = [
                field for field in required_fields
                if field not in result
            ]

            if missing:
                raise ValueError(
                    "Отсутствуют обязательные поля: "
                    + ", ".join(missing)
                )

            # Эти списки необязательны.
            # Если GigaChat их не вернул, используем пустые списки.
            for field in optional_list_fields:
                if field not in result:
                    result[field] = []

                elif not isinstance(result[field], list):
                    result[field] = []

            return result

        except Exception as error:
            print(
                f"Предупреждение: попытка {attempt + 1} из 2 "
                f"завершилась ошибкой: {error}"
            )

            if attempt == 0:
                prompt += (
                    "\nПредыдущий ответ некорректен. Верни только один JSON "
                    "со всеми обязательными полями, без Markdown и пояснений."
                )
            else:
                raise ValueError(
                    "Не удалось получить корректный JSON после двух "
                    f"попыток: {error}"
                ) from error

    raise ValueError(
        "Не удалось получить корректный JSON от GigaChat."
    )

# ============================================================
# ПРОМПТ
# ============================================================

def build_analysis_prompt(data, cv_text):
    structured_data = format_structured_data(data)

    return f"""
Ты — строгий помощник по анализу вакансий Python-разработчика.
Сравни вакансию с резюме и оцени её соответствие.

КАНДИДАТ:
- Ищет первую коммерческую работу Python-разработчиком.
- Коммерческого оплачиваемого опыта Python-разработки нет.
- 2 года 8 месяцев — обучение, учебная практика и личные проекты,
  а не стаж в компании и не коммерческий опыт.
- Пять лет управления гостиничным комплексом не являются стажем Python-разработки.
- Только полностью удалённая работа, доступная из России.
- Только полная занятость; офис, гибрид, переезд и частичная занятость не подходят.
- Компания должна официально нанимать сотрудников в России;
  зарубежная штаб-квартира допустима.

ЦЕЛЕВЫЕ РОЛИ:
Junior Python Developer, Python Developer, Python Backend Developer,
Junior Backend Developer с Python, Django Developer,
Django REST Framework Developer, Backend Developer с Python.

РОЛЬ:
- Проверяй фактическую специализацию, а не наличие слова Python.
- Python backend может подходить.
- Python Fullstack — ручная проверка, если backend и frontend действительно оба существенны.
- Frontend-first React/Flutter/Vue/Angular с Python как дополнительным backend не подходит.
- Java, QA и нерелевантные позиции не подходят.
- Middle — ручная проверка.
- Senior, Lead, Principal, Architect — не автоматический отклик.

КОММЕРЧЕСКИЙ ОПЫТ:
- Обучение и личные проекты не являются коммерческим стажем.
- Явно обязательный коммерческий опыт отмечай required.
- Явно желательный — preferred.
- Прямое указание, что коммерческий опыт не требуется, — not_required.
- Если прямых подтверждений нет — unknown.
- Не выводи обязательность коммерческого опыта только из количества лет.
- Не считай общие «2 года Python» автоматически коммерческими годами.
- «3+ года коммерческого опыта» в требованиях — обязательное условие.
- Не добавляй коммерческий опыт в missing_skills.

НАВЫКИ:
- Сравни требования с резюме.
- Не добавляй навыки из резюме в missing_skills.
- Не выдумывай навыки.
- Коммерческий опыт не является техническим навыком.

УСЛОВИЯ:
- Не додумывай неизвестные факты.
- Если remote допускается наряду с офисом/гибридом,
  не утверждай, что полностью удалённая работа гарантирована.
- Неизвестная возможность работать из России — unknown.
- Неизвестное официальное трудоустройство в России — unknown.
- Не считай наличие ООО, ИП или АО доказательством официального найма в России.
- Не считай отсутствие сведений подтверждением.

EVIDENCE:
- Evidence должен быть дословной цитатой из описания
  или точным значением поля карточки.
- Не придумывай цитаты.
- При отсутствии подтверждения — пустая строка.

match_score — целое число от 0 до 100.

Допустимые значения:
remote_status: yes/no/unknown
remote_from_russia: yes/no/unknown
employment_type: full/part/project/unknown
work_schedule: full_day/part_day/shift/flexible/unknown
employer_in_russia: yes/no/unknown
commercial_experience: required/preferred/not_required/unknown

Верни только JSON:
{{
  "match_score": 0,
  "remote_status": "unknown",
  "remote_from_russia": "unknown",
  "employment_type": "unknown",
  "work_schedule": "unknown",
  "employer_in_russia": "unknown",
  "commercial_experience": "unknown",
  "reason": "",
  "remote_evidence": "",
  "remote_from_russia_evidence": "",
  "employment_type_evidence": "",
  "work_schedule_evidence": "",
  "employer_evidence": "",
  "commercial_experience_evidence": "",
  "missing_skills": [],
  "experience_concerns": []
}}

РЕЗЮМЕ:
{cv_text}

ВАКАНСИЯ:
Название: {data["title"]}
Компания: {data["company"]}
Описание:
{data["description"]}

СТРУКТУРИРОВАННЫЕ ДАННЫЕ:
{structured_data}
"""


# ============================================================
# ФОРМАТ РАБОТЫ
# ============================================================


def determine_remote_status(data):
    """
    Определяет удалённость по карточке и описанию.

    Если источники противоречат друг другу, полностью удалённый
    формат не подтверждается.
    """

    work_format = data.get("work_format", [])
    description = normalize_text(data.get("description", ""))

    if not isinstance(work_format, list):
        work_format = [str(work_format)] if work_format else []

    format_evidence = "; ".join(
        str(item) for item in work_format
    )

    format_text = normalize_text(format_evidence)

    remote_patterns = (
        r"удал[её]н\w*",
        r"дистанцион\w*",
        r"\bremote\b",
    )

    hybrid_patterns = (
        r"гибрид\w*",
        r"\bhybrid\b",
        r"офис\s*/\s*удал[её]н\w*",
        r"удал[её]н\w*\s*/\s*офис",
        r"на\s+месте\s+работодателя",
        r"\bon[- ]site\b",
        r"работа\s+в\s+офисе",
        r"офисн\w*\s+формат",
        r"обязательн\w*.{0,50}посещ\w*.{0,30}офис",
        r"посещ\w*.{0,50}офис.{0,50}обязательн\w*",
    )

    negative_remote_patterns = (
        r"не\s+предусмотрен\w*.{0,40}удал[её]н\w*",
        r"не\s+удал[её]н\w*",
        r"удал[её]н\w*.{0,40}не\s+предусмотрен\w*",
        r"только\s+офис",
        r"работа\s+только\s+в\s+офисе",
    )

    def contains_any(text, patterns):
        return any(
            re.search(pattern, text)
            for pattern in patterns
        )

    structured_remote = contains_any(
        format_text,
        remote_patterns,
    )

    structured_hybrid = contains_any(
        format_text,
        hybrid_patterns,
    )

    description_hybrid = contains_any(
        description,
        hybrid_patterns,
    )

    description_negative = contains_any(
        description,
        negative_remote_patterns,
    )

    # Явное отрицание удалённого формата.
    if description_negative:
        return (
            "no",
            "В описании обнаружено прямое ограничение удалённой работы."
        )

    # В карточке указан гибридный или офисный формат.
    if structured_hybrid:
        return "no", format_evidence

    # Карточка обещает удалёнку, но описание противоречит ей.
    if structured_remote and description_hybrid:
        return (
            "no",
            "Карточка указывает удалённый формат, "
            "но описание содержит гибридные или офисные условия."
        )

    # Карточка однозначно указывает только удалённую работу.
    if structured_remote:
        return "yes", format_evidence

    # Если структурированных данных нет, анализируем описание.
    description_remote = contains_any(
        description,
        remote_patterns,
    )

    if description_remote and description_hybrid:
        return (
            "unknown",
            "В описании одновременно упоминаются удалённый "
            "и офисный/гибридный форматы."
        )

    if description_hybrid:
        return (
            "no",
            "В описании обнаружен гибридный или офисный формат."
        )

    if description_remote:
        return (
            "yes",
            "Удалённый формат указан в описании вакансии."
        )

    if format_evidence:
        return "unknown", format_evidence

    return "unknown", ""

# ============================================================
# ЧАСОВЫЕ ПОЯСА
# ============================================================

def detect_timezone_restriction(data):
    """
    Проверяет явное ограничение по разнице времени.

    Для кандидата UTC+5 разница с Владивостоком UTC+10 равна 5 часам.
    """
    text = normalize_text(data.get("description", ""))

    patterns = [
        r"(?:не\s+более|до|максимум)\s*(\d+)\s*час\w*"
        r".{0,50}(?:разниц\w*\s+с\s+)?владивосток",

        r"владивосток.{0,80}"
        r"(?:не\s+более|до|максимум)\s*(\d+)\s*час\w*",

        r"не\s+более\s*(\d+)\s*час\w*"
        r"\s*(?:разниц\w*\s+)?(?:с|от)\s+владивосток",
    ]

    for pattern in patterns:
        match = re.search(pattern, text)

        if match:
            allowed_hours = int(match.group(1))
            difference = abs(
                VLADIVOSTOK_UTC_OFFSET - CANDIDATE_UTC_OFFSET
            )

            if difference <= allowed_hours:
                return "compatible", match.group(0)

            return "incompatible", match.group(0)

    if re.search(r"часов\w*\s+пояс|часов\w*\s+зон", text):
        return (
            "unknown",
            "В описании есть упоминание часового пояса; требуется уточнение."
        )

    return "unknown", ""


# ============================================================
# ВАЛИДАЦИЯ
# ============================================================

def validate_result(result, data):
    """Нормализует значения GigaChat и проверяет evidence."""
    defaults = {
        "match_score": 0,
        "remote_status": "unknown",
        "remote_from_russia": "unknown",
        "employment_type": "unknown",
        "work_schedule": "unknown",
        "employer_in_russia": "unknown",
        "commercial_experience": "unknown",
        "reason": "",
        "remote_evidence": "",
        "remote_from_russia_evidence": "",
        "employment_type_evidence": "",
        "work_schedule_evidence": "",
        "employer_evidence": "",
        "commercial_experience_evidence": "",
        "missing_skills": [],
        "experience_concerns": [],
    }

    if not isinstance(result, dict):
        result = {}

    missing = [
        key for key in defaults
        if key not in result
    ]

    if missing:
        print(
            "Предупреждение: отсутствуют поля: "
            + ", ".join(missing)
        )

    for key, value in defaults.items():
        result.setdefault(key, value)

    allowed = {
        "remote_status": {"yes", "no", "unknown"},
        "remote_from_russia": {"yes", "no", "unknown"},
        "employment_type": {"full", "part", "project", "unknown"},
        "work_schedule": {
            "full_day", "part_day", "shift", "flexible", "unknown"
        },
        "employer_in_russia": {"yes", "no", "unknown"},
        "commercial_experience": {
            "required", "preferred", "not_required", "unknown"
        },
    }

    score = result["match_score"]

    if (
            isinstance(score, bool)
            or not isinstance(score, (int, float))
            or not math.isfinite(score)
    ):
        score = 0

    result["match_score"] = max(0, min(100, int(score)))

    for field, values in allowed.items():
        value = result[field]

        if (
            not isinstance(value, str)
            or value.strip().lower() not in values
        ):
            result[field] = "unknown"
        else:
            result[field] = value.strip().lower()

    text_fields = [
        "reason",
        "remote_evidence",
        "remote_from_russia_evidence",
        "employment_type_evidence",
        "work_schedule_evidence",
        "employer_evidence",
        "commercial_experience_evidence",
    ]

    for field in text_fields:
        if not isinstance(result[field], str):
            result[field] = ""

    for field in ("missing_skills", "experience_concerns"):
        if not isinstance(result[field], list):
            result[field] = []

        result[field] = [
            str(item).strip()
            for item in result[field]
            if isinstance(item, (str, int, float))
            and not isinstance(item, bool)
            and item is not None
            and str(item).strip()
        ]

    source = normalize_text(
        str(data.get("description") or "")
        + " "
        + str(data.get("company") or "")
        + " "
        + format_structured_data(data)
    )

    evidence_map = {
        "remote_status": "remote_evidence",
        "remote_from_russia": "remote_from_russia_evidence",
        "employment_type": "employment_type_evidence",
        "work_schedule": "work_schedule_evidence",
        "employer_in_russia": "employer_evidence",
        "commercial_experience": "commercial_experience_evidence",
    }

    for status_field, evidence_field in evidence_map.items():
        evidence = result[evidence_field]

        if (
            not evidence
            or normalize_text(evidence) not in source
        ):
            if evidence:
                print(
                    "Предупреждение: evidence для "
                    f"{status_field} не найдено в источнике."
                )

            result[status_field] = "unknown"
            result[evidence_field] = ""

    return result


# ============================================================
# КЛАССИФИКАЦИЯ РОЛИ
# ============================================================


def check_position(title, description):
    """Классифицирует роль: yes / no / review / senior."""

    title_lower = normalize_text(title)
    description_lower = normalize_text(description)

    excluded_patterns = [
        r"\bqa\b",
        r"\bquality assurance\b",
        r"тестировщик",
        r"инженер по тестированию",
        r"автоматизатор тестирования",
        r"\bjava\b",
        r"java[- ]разработчик",
        r"разработчик java",
    ]

    for pattern in excluded_patterns:
        if re.search(pattern, title_lower):
            return (
                "no",
                "Название должности не соответствует поиску Python-разработчика."
            )

    senior_patterns = [
        r"\bsenior\b",
        r"\blead\b",
        r"\bprincipal\b",
        r"\barchitect\b",
        r"\btech lead\b",
        r"ведущий разработчик",
        r"руководитель разработки",
        r"архитектор",
    ]

    for pattern in senior_patterns:
        if re.search(pattern, title_lower):
            return (
                "senior",
                "В названии указан уровень Senior / Lead / Architect."
            )

    middle_patterns = [
        r"\bmiddle\b",
        r"\bmid[- ]level\b",
        r"мидл",
    ]

    for pattern in middle_patterns:
        if re.search(pattern, title_lower):
            return (
                "review",
                "Указан уровень Middle; требуется ручная проверка."
            )

    middle_description_patterns = [
        r"\bmiddle[- ]level\b",
        r"\bmiddle developer\b",
        r"уровень\s+middle",
        r"мидл[- ]разработчик",
    ]

    for pattern in middle_description_patterns:
        if re.search(pattern, description_lower):
            return (
                "review",
                "В описании указан уровень Middle; требуется ручная проверка."
            )

    is_fullstack = bool(
        re.search(
            r"full[\s-]?stack|фулстек|фуллстек",
            title_lower
        )
    )

    python_patterns = [
        r"python",
        r"\bdjango\b",
        r"\bdrf\b",
        r"django rest framework",
        r"\bfastapi\b",
        r"\bflask\b",
    ]

    python_in_title = any(
        re.search(pattern, title_lower)
        for pattern in python_patterns
    )

    frontend_primary_patterns = [
        r"ядро\s+react",
        r"основа\s+react",
        r"react\s*\+\s*flutter",
        r"flutter\s*\+\s*react",
        r"frontend[- ]first",
        r"frontend\s+developer",
        r"фронтенд[- ]разработчик",
        r"преимущественно\s+frontend",
        r"преимущественно\s+фронтенд",
        r"основн\w*\s+задач\w*.{0,100}react",
        r"основн\w*\s+задач\w*.{0,100}flutter",
    ]

    if is_fullstack:
        frontend_primary = any(
            re.search(pattern, title_lower)
            or re.search(pattern, description_lower)
            for pattern in frontend_primary_patterns
        )

        if frontend_primary:
            return (
                "no",
                "Основная специализация Fullstack-вакансии связана "
                "с frontend, а не Python backend."
            )

        if python_in_title:
            return (
                "review",
                "Python присутствует в Fullstack-должности; "
                "нужно проверить долю backend/frontend."
            )

        return (
            "no",
            "Fullstack-должность не подтверждает Python backend "
            "как основную специализацию."
        )

    backend_title = bool(
        re.search(r"\bbackend\b|бэкенд|бэкэнд", title_lower)
    )

    python_in_description = bool(
        re.search(
            r"python|django|\bdrf\b|fastapi|flask",
            description_lower
        )
    )

    java_in_description = bool(
        re.search(r"\bjava\b|spring\s+boot|\bspring\b", description_lower)
    )

    java_primary_patterns = [
        r"основн\w*.{0,60}\bjava\b",
        r"\bjava\b.{0,60}основн\w*",
        r"разработк\w*.{0,60}\bjava\b",
        r"\bjava\b.{0,60}(?:spring|spring\s+boot)",
        r"основн\w*.{0,60}\bspring\b",
    ]

    java_is_primary = any(
        re.search(pattern, description_lower)
        for pattern in java_primary_patterns
    )

    if backend_title and java_is_primary:
        return (
            "no",
            "Основная специализация Backend-вакансии — Java, "
            "а не Python."
        )

    if backend_title and java_in_description and python_in_description:
        return (
            "review",
            "В описании упоминаются Java и Python. "
            "Необходимо уточнить основной язык разработки."
        )

    if python_in_title or (backend_title and python_in_description):
        return "yes", ""

    return (
        "no",
        "В названии не обнаружена подходящая специализация Python."
    )

# ============================================================
# COMMERCIAL EXPERIENCE
# ============================================================






def detect_commercial_experience(data):
    """
    Определяет требования вакансии к коммерческому опыту.

    Возвращает:
        required     — коммерческий опыт явно обязателен;
        preferred    — коммерческий опыт желателен;
        not_required — коммерческий опыт не обязателен;
        unknown      — обязательность не подтверждена.
    """

    if isinstance(data, dict):
        description = data.get("description", "")
    else:
        description = data

    description = normalize_text(description)

    if not description:
        return "unknown", ""

    # --------------------------------------------------------
    # 1. Противоречивые требования
    # --------------------------------------------------------

    contradiction_patterns = [
        (
            r"коммерческ\w+\s+опыт\w*"
            r"[^.!?;\n]{0,80}не\s+обязател\w*"
            r"[^.!?;\n]{0,100}(?:но|однако)"
            r"[^.!?;\n]{0,80}(?:требуется|обязателен|необходим)"
        ),
        (
            r"(?:требуется|обязателен|необходим)"
            r"[^.!?;\n]{0,100}"
            r"(?:коммерческ\w+\s+опыт\w*|"
            r"опыт\s+коммерческ\w+\s+разработк\w*)"
            r"[^.!?;\n]{0,100}"
            r"(?:но|однако)[^.!?;\n]{0,80}не\s+обязател\w*"
        ),
    ]

    for pattern in contradiction_patterns:
        if re.search(pattern, description):
            return "unknown", ""

    # --------------------------------------------------------
    # 2. Коммерческий опыт не обязателен
    # --------------------------------------------------------

    not_required_patterns = [
        (
            r"коммерческ\w+\s+опыт\w*"
            r"[^.!?;\n]{0,40}не\s+обязател\w*"
        ),
        (
            r"отсутствие\s+коммерческ\w+\s+опыт\w*"
            r"[^.!?;\n]{0,60}не\s+является\s+"
            r"(?:препятствием|проблемой)"
        ),
        (
            r"без\s+коммерческ\w+\s+опыт\w*"
            r"[^.!?;\n]{0,50}(?:можно|готовы|рассматриваем)"
        ),
        (
            r"коммерческ\w+\s+опыт\w*"
            r"[^.!?;\n]{0,60}не\s+требуется"
        ),
        (
            r"не\s+требуется"
            r"[^.!?;\n]{0,60}коммерческ\w+\s+опыт\w*"
        ),
        (
            r"коммерческ\w+\s+опыт\w*"
            r"[^.!?;\n]{0,80}не\s+является\s+"
            r"(?:обязательным|необходимым)"
        ),
    ]

    for pattern in not_required_patterns:
        match = re.search(pattern, description)

        if match:
            return "not_required", match.group(0)

    # --------------------------------------------------------
    # 3. Коммерческий опыт явно обязателен
    # --------------------------------------------------------

    required_patterns = [
        r"требуется\s+коммерческ\w+\s+опыт\w*",

        (
            r"коммерческ\w+\s+опыт\w*"
            r"[^.!?;\n]{0,60}"
            r"(?:обязателен|обязательно|необходим|необходимо)"
        ),

        (
            r"(?:обязателен|обязательно|необходим|необходимо)"
            r"[^.!?;\n]{0,80}"
            r"(?:коммерческ\w+\s+опыт\w*|"
            r"опыт\s+работы\s+с\s+коммерческими\s+проектами)"
        ),

        r"требуется\s+опыт\s+работы\s+с\s+коммерческими\s+проектами",

        (
            r"опыт\s+коммерческ\w+\s+разработк\w*"
            r"[^.!?;\n]{0,60}"
            r"(?:обязателен|обязательно|необходим|необходимо)"
        ),
    ]

    for pattern in required_patterns:
        match = re.search(pattern, description)

        if match:
            return "required", match.group(0)

    # --------------------------------------------------------
    # 4. Коммерческий опыт желателен
    # --------------------------------------------------------

    preferred_markers = (
        r"(?:приветствуется|желателен|желательно|"
        r"будет\s+плюсом|будет\s+преимуществом)"
    )

    preferred_patterns = [
        (
            r"коммерческ\w+\s+опыт\w*"
            r"[^.!?;\n]{0,80}" + preferred_markers
        ),

        (
            r"опыт\s+коммерческ\w+\s+разработк\w*"
            r"[^.!?;\n]{0,80}" + preferred_markers
        ),

        (
            preferred_markers
            + r"[^.!?;\n]{0,80}коммерческ\w+\s+опыт\w*"
        ),

        (
            r"будет\s+(?:плюсом|преимуществом)"
            r"[^.!?;\n]{0,80}"
            r"(?:коммерческ\w+\s+опыт\w*|"
            r"коммерческ\w+\s+разработк\w*)"
        ),
    ]

    for pattern in preferred_patterns:
        match = re.search(pattern, description)

        if match:
            return "preferred", match.group(0)

    # --------------------------------------------------------
    # 5. Коммерческий опыт упоминается, но требование неясно
    # --------------------------------------------------------

    ambiguous_patterns = [
        r"коммерческ\w+\s+опыт\w*",
        r"опыт\s+коммерческ\w+\s+разработк\w*",
        r"коммерческ\w+\s+разработк\w*",
        r"коммерческ\w+\s+проект\w*",
    ]

    for pattern in ambiguous_patterns:
        match = re.search(pattern, description)

        if match:
            return "unknown", ""

    return "unknown", ""

# ============================================================
# MISSING SKILLS
# ============================================================


def is_commercial_experience_phrase(value):
    """Проверяет, относится ли замечание к коммерческому опыту."""
    text = normalize_text(str(value))

    patterns = [
        r"коммерческ\w*\s+(?:опыт\w*|стаж\w*|разработк\w*)",
        r"опыт\w*.{0,60}коммерческ\w*",
        r"коммерческ\w*.{0,80}(?:отсутств\w*|нет\s+опыт\w*)",
        r"отсутств\w*.{0,80}коммерческ\w*",
        r"нет\s+коммерческ\w*\s+опыт\w*",
        r"commercial\s+experience",
        r"commercial\s+development\s+experience",
    ]

    return any(
        re.search(pattern, text)
        for pattern in patterns
    )

# ============================================================
# EXPERIENCE CONCERNS
# ============================================================


def filter_experience_concerns(items, commercial_status):
    """
    Убирает замечания о коммерческом опыте из списка concerns.

    Коммерческий опыт обрабатывается отдельно в
    synchronize_decision_reason(), поэтому здесь не нужно
    добавлять повторные формулировки.
    """
    if not isinstance(items, list):
        return []

    filtered = []
    seen = set()

    for item in items:
        if not isinstance(item, str):
            continue

        value = item.strip()

        if not value:
            continue

        # Коммерческий опыт отдельно обрабатывается
        # на основании проверенного Python-статуса.
        if is_commercial_experience_phrase(value):
            continue

        normalized = normalize_text(value)

        if normalized in seen:
            continue

        filtered.append(value)
        seen.add(normalized)

    return filtered

def filter_missing_skills(items):
    """
    Удаляет из missing_skills коммерческий опыт и дубли.

    Не удаляет обычные технические требования вроде Django,
    PostgreSQL, Redis или Docker.
    """
    if not isinstance(items, list):
        return []

    filtered = []
    seen = set()

    for item in items:
        if not isinstance(item, str):
            continue

        value = item.strip()

        if not value:
            continue

        normalized = normalize_text(value)

        # Коммерческий опыт обрабатывается отдельно.
        if is_commercial_experience_phrase(value):
            continue

        # Удаляем повторяющиеся замечания.
        if normalized in seen:
            continue

        filtered.append(value)
        seen.add(normalized)

    return filtered

# ============================================================
# ПРИЧИНЫ
# ============================================================

def synchronize_decision_reason(result, role_status, role_reason):
    """Составляет объяснение из проверенных Python статусов."""
    reasons = []

    remote = result.get("remote_status", "unknown")
    from_russia = result.get("remote_from_russia", "unknown")
    employment = result.get("employment_type", "unknown")
    schedule = result.get("work_schedule", "unknown")
    employer = result.get("employer_in_russia", "unknown")
    commercial = result.get("commercial_experience", "unknown")

    if role_status in {"no", "review"} and role_reason:
        reasons.append(role_reason)

    elif role_status == "senior":
        reasons.append(
            "Уровень Senior/Lead/Architect не соответствует "
            "поиску первой коммерческой junior-позиции."
        )

    if remote == "no":
        reasons.append(
            "Полностью удалённый формат не подходит: "
            "указан офисный или гибридный формат."
        )

    elif remote == "unknown":
        reasons.append(
            "Полностью удалённый формат работы не подтверждён."
        )

    if from_russia == "no":
        reasons.append(
            "Работа из России не разрешена или не предусмотрена."
        )

    elif from_russia == "unknown":
        reasons.append(
            "Возможность работать из России не подтверждена."
        )

    if employment == "project":
        reasons.append(
            "Указан проектный/разовый формат, "
            "не соответствующий предпочтению постоянной полной занятости."
        )

    elif employment == "part":
        reasons.append("Указана частичная занятость.")

    elif employment == "unknown":
        reasons.append("Тип занятости не удалось подтвердить.")

    if schedule == "shift":
        reasons.append("Указан сменный график.")

    elif schedule == "part_day":
        reasons.append("Указан неполный рабочий день.")

    elif schedule == "flexible":
        reasons.append(
            "Гибкий график требует уточнения, "
            "является ли он полной занятостью."
        )

    elif schedule == "unknown":
        evidence = result.get("work_schedule_evidence", "")

        if evidence:
            reasons.append(
                f"График нестандартный или не классифицирован "
                f"({evidence}); требуется проверка."
            )
        else:
            reasons.append(
                "Стандартный полный рабочий день не подтверждён."
            )

    if employer == "no":
        reasons.append(
            "Официальное трудоустройство в России не предусмотрено "
            "или недоступно."
        )

    elif employer == "unknown":
        reasons.append(
            "Не подтверждено официальное трудоустройство "
            "кандидата в России."
        )

    if commercial == "required":
        reasons.append(
            "В вакансии требуется коммерческий опыт разработки, "
            "которого у кандидата нет; учебные и личные проекты "
            "не считаются коммерческим стажем."
        )

    elif commercial == "preferred":
        reasons.append(
            "Коммерческий опыт указан как преимущество, "
            "но не как обязательное условие."
        )

    elif commercial == "not_required":
        reasons.append(
            "Подтверждено, что коммерческий опыт не обязателен."
        )

    else:
        reasons.append(
            "Требование к коммерческому опыту не удалось однозначно определить."
        )

    timezone_status = result.get(
        "timezone_compatibility",
        "unknown"
    )

    timezone_evidence = result.get("timezone_evidence", "")

    if timezone_status == "incompatible":
        reasons.append(
            "Ограничение по часовому поясу не подходит кандидату"
            + (
                f": {timezone_evidence}."
                if timezone_evidence
                else "."
            )
        )

    elif timezone_status == "unknown" and timezone_evidence:
        reasons.append(
            "Указано ограничение по часовому поясу; требуется уточнение."
        )

    result["missing_skills"] = filter_missing_skills(
        result.get("missing_skills", [])
    )

    result["experience_concerns"] = filter_experience_concerns(
        result.get("experience_concerns", []),
        commercial,
    )

    if result["missing_skills"]:
        reasons.append(
            "Дополнительно изучить: "
            + ", ".join(result["missing_skills"])
            + "."
        )

    # Добавляем только оставшиеся содержательные замечания.
    non_commercial_concerns = [
        item
        for item in result["experience_concerns"]
        if not is_commercial_experience_phrase(item)
    ]

    if non_commercial_concerns:
        reasons.append(
            "Дополнительные замечания: "
            + "; ".join(non_commercial_concerns)
            + "."
        )

    result["reason"] = " ".join(reasons)


# ============================================================
# РЕШЕНИЕ
# ============================================================

def determine_decision(result, role_status):
    """Принимает окончательное решение; unknown ведёт к review."""
    remote = result.get("remote_status", "unknown")
    from_russia = result.get("remote_from_russia", "unknown")
    employment = result.get("employment_type", "unknown")
    schedule = result.get("work_schedule", "unknown")
    employer = result.get("employer_in_russia", "unknown")
    commercial = result.get("commercial_experience", "unknown")
    timezone = result.get("timezone_compatibility", "unknown")

    hard_no = (
        remote == "no"
        or from_russia == "no"
        or employment in {"part", "project"}
        or schedule in {"part_day", "shift"}
        or employer == "no"
        or commercial == "required"
        or timezone == "incompatible"
        or role_status in {"no", "senior"}
    )

    if hard_no:
        return "skip"

    needs_review = (
        remote != "yes"
        or from_russia != "yes"
        or employment != "full"
        or schedule != "full_day"
        or employer != "yes"
        or commercial != "not_required"
        or (
            timezone == "unknown"
            and bool(result.get("timezone_evidence"))
        )
        or role_status == "review"
    )

    if needs_review:
        return "review"

    try:
        score = int(result.get("match_score", 0))
    except (TypeError, ValueError):
        return "review"

    if score >= AUTO_APPLY_SCORE:
        return "apply"

    if score >= REVIEW_SCORE:
        return "review"

    return "skip"


# ============================================================
# ОСНОВНОЙ АНАЛИЗ
# ============================================================

def analyze_vacancy(client, vacancy, cv_text):
    """Анализирует вакансию; финальное решение принимает Python."""
    data = get_vacancy_data(vacancy)

    title = data["title"]
    company = data["company"]
    description = data["description"]
    link = data["link"]

    if not description.strip():
        raise ValueError("У вакансии отсутствует описание")

    print(f"Анализируем: {title}")

    result = request_analysis_json(
        client,
        build_analysis_prompt(data, cv_text)
    )

    result = validate_result(result, data)

    # --------------------------------------------------------
    # Коммерческий опыт
    # --------------------------------------------------------

    commercial_status, commercial_evidence = (
        detect_commercial_experience(data)
    )

    result["commercial_experience"] = commercial_status
    result["commercial_experience_evidence"] = commercial_evidence

    # --------------------------------------------------------
    # Удалённый формат
    # --------------------------------------------------------

    remote_status, remote_evidence = determine_remote_status(data)

    result["remote_status"] = remote_status
    result["remote_evidence"] = remote_evidence

    # --------------------------------------------------------
    # Возможность работать из России
    # --------------------------------------------------------

    remote_russia_status, remote_russia_evidence = (
        detect_remote_from_russia(data)
    )

    result["remote_from_russia"] = remote_russia_status
    result["remote_from_russia_evidence"] = remote_russia_evidence

    # --------------------------------------------------------
    # Российский работодатель
    # --------------------------------------------------------

    employer_status, employer_evidence = (
        detect_employer_in_russia(data)
    )

    result["employer_in_russia"] = employer_status
    result["employer_evidence"] = employer_evidence

    # --------------------------------------------------------
    # Занятость и график
    # --------------------------------------------------------

    employment_status, employment_evidence = (
        determine_employment_type(data)
    )

    result["employment_type"] = employment_status
    result["employment_type_evidence"] = employment_evidence

    schedule_status, schedule_evidence = (
        determine_work_schedule(data)
    )

    result["work_schedule"] = schedule_status
    result["work_schedule_evidence"] = schedule_evidence

    # --------------------------------------------------------
    # Часовой пояс
    # --------------------------------------------------------

    timezone_status, timezone_evidence = (
        detect_timezone_restriction(data)
    )

    result["timezone_compatibility"] = timezone_status
    result["timezone_evidence"] = timezone_evidence

    # --------------------------------------------------------
    # Классификация роли
    # --------------------------------------------------------

    role_status, role_reason = check_position(
        title,
        description
    )

    result["role_status"] = role_status
    result["role_reason"] = role_reason or ""

    # --------------------------------------------------------
    # Очистка списков
    # --------------------------------------------------------

    result["missing_skills"] = filter_missing_skills(
        result.get("missing_skills", [])
    )

    result["experience_concerns"] = filter_experience_concerns(
        result.get("experience_concerns", []),
        commercial_status,
    )

    # --------------------------------------------------------
    # Итоговое решение
    # --------------------------------------------------------

    decision = determine_decision(result, role_status)
    result["decision"] = decision

    synchronize_decision_reason(
        result,
        role_status,
        role_reason,
    )

    # --------------------------------------------------------
    # Сохраняем данные вакансии
    # --------------------------------------------------------

    result.update({
        "title": title,
        "company": company,
        "link": link,
        "skills": data["skills"],
        "conditions": data["conditions"],
        "work_format": data["work_format"],
        "decision": decision,
    })

    return result
