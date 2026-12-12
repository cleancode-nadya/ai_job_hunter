
import json
from pathlib import Path

path = Path(__file__).resolve().parent / "vacancies.json"

with open(path, "r", encoding="utf-8") as file:
    vacancies = json.load(file)

for vacancy in vacancies:
    title = vacancy.get("title", "Без названия")
    description = vacancy.get("description", "")

    print("\n" + "=" * 60)
    print(title)
    print("Длина описания:", len(description), "символов")
    print("-" * 60)
    print(description[:1500])
