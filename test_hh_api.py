
import httpx


url = "https://api.hh.ru/vacancies"

headers = {
"User-Agent": "AIJobHunter/0.1"
}

params = {
    "text": "Junior Python Developer",
    "area": 113,
    "schedule": "remote",
    "per_page": 5,
}

print("Проверяем подключение к API HH.ru...")

try:
    response = httpx.get(
        url,
        headers=headers,
        params=params,
        timeout=20,
    )

    print("HTTP-статус:", response.status_code)

    response.raise_for_status()

    data = response.json()

    print("Найдено вакансий:", data.get("found", 0))
    print("\nПервые вакансии:\n")

    for vacancy in data.get("items", []):
        print("Должность:", vacancy.get("name"))
        print(
            "Компания:",
            vacancy.get("employer", {}).get("name")
        )
        print("Ссылка:", vacancy.get("alternate_url"))
        print("-" * 50)

except httpx.HTTPStatusError as error:
    print("Сервер вернул ошибку:")
    print(error.response.status_code)
    print(error.response.text[:1000])

except httpx.RequestError as error:
    print("Ошибка подключения:", error)
