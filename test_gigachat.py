
import os
from pathlib import Path

from dotenv import load_dotenv
from gigachat import GigaChat

load_dotenv()

auth_key = os.getenv("GIGACHAT_AUTH_KEY")

if not auth_key:
    raise ValueError("Не найден GIGACHAT_AUTH_KEY в файле .env")

certificate_path = (
    Path(__file__).parent
    / "certs"
    / "russian_trusted_root_ca_pem.crt"
)

if not certificate_path.exists():
    raise FileNotFoundError("Не найден SSL-сертификат")

with GigaChat(
    credentials=auth_key,
    ca_bundle_file=str(certificate_path),
    model="GigaChat-2",
) as client:

    response = client.chat.create(
        "Ответь одной фразой: GigaChat подключён и готов анализировать вакансии!"
    )

    print("Ответ GigaChat:")
    print(response.messages[0].content[0].text)
