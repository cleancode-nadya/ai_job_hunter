from playwright.sync_api import sync_playwright


def save_session():
    with sync_playwright() as p:
        # Запускаем браузер в видимом режиме (headless=False), чтобы вы могли войти
        print("Запускаем браузер...")
        browser = p.chromium.launch(headless=False)

        # Создаем новый контекст
        context = browser.new_context()
        page = context.new_page()

        # Переходим на страницу авторизации hh.ru
        page.goto("https://hh.ru/account/login")

        print("\n" + "=" * 50)
        print("ВНИМАНИЕ! В открывшемся окне браузера:")
        print("1. Войдите в свой аккаунт hh.ru (введите логин/пароль).")
        print("2. Если попросит капчу или код из СМС — введите их.")
        print("3. Убедитесь, что вы видите свою главную страницу соискателя.")
        print("=" * 50 + "\n")

        # Скрипт будет ждать, пока вы не нажмете Enter в терминале
        input("После успешного входа нажмите ENTER в этом терминале...")

        # Сохраняем состояние (cookies + localStorage) в файл
        session_file = "sources/hh_session.json"
        context.storage_state(path=session_file)

        print(f"\n✅ Сессия успешно сохранена в файл: {session_file}")
        print("Теперь агент сможет использовать эти данные для входа без пароля.")

        browser.close()


if __name__ == "__main__":
    save_session()
