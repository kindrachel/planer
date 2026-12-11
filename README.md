![Баннер Planer Bot](assets/baner.png)


# 📅 Planer Bot — Минималистичный таск-трекер и заметки в Telegram

Современный, быстрый и не перегруженный планировщик задач прямо внутри Telegram. Построен на асинхронном стеке **Python (aiogram 3 + SQLAlchemy)** с использованием интерфейса **Single-Screen UI** и интерактивных кнопок внутри сообщений (**Rich Messages / Bot API 10.3+**).

| Главный экран планера | Заметки и настройки |
| :---: | :---: |
| <img src="assets/plan.png" width="280">      | <img src="assets/notes.png" width="280">     |
| <img src="assets/plandelete.png" width="280">| <img src="assets/newnotes.png" width="280">  |
|                                              | <img src="assets/settings.png" width="280">  |

---

## ✨ Основные возможности

* **Интерфейс «одного окна» (Single-Screen UI):** Никакого спама в чате. Вся навигация, переключение вкладок и отметка задач происходят внутри одного обновляемого сообщения.
* **4 горизонта планирования:** Удобное разделение задач на **День**, **Неделю**, **Месяц** и **Год**.
* **Мгновенный ввод без лишних кликов (Zero-Click Input):**
  * Обычный текст в чат — автоматическая задача на **День**.
  * `# текст` — задача на **Неделю**.
  * `@ текст` — задача на **Месяц**.
  * `? текст` — быстрое сохранение в **Заметки**.
* **Умные дайджесты:** Автоматические утренние сводки (`09:00`) и вечерние итоги дня (`21:00`) с учётом часового пояса пользователя.
* **Готовность к монетизации:** Встроенная архитектура лимитов Free/PRO, блокировка премиум-разделов и задел под приём платежей.

---

## 🛠 Технологический стек

* **Язык:** Python 3.11+
* **Фреймворк:** aiogram 3.x (поддержка Rich Messages)
* **База данных:** SQLAlchemy 2.0 (Async) + aiosqlite (легко масштабируется на PostgreSQL)
* **Планировщик задач:** APScheduler

---

## 🚀 Быстрый запуск

1. **Клонируйте репозиторий:**
   ```bash
   git clone https://github.com
   cd planer-bot
   ```

2. **Создайте и активируйте виртуальное окружение:**
   ```bash
   python -m venv .venv
   # Для Windows:
   .venv\Scripts\activate
   # Для Linux/macOS:
   source .venv/bin/activate
   ```

3. **Установите зависимости:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Настройте переменные окружения:**
   Создайте файл `.env` в корне проекта и укажите токен бота (и прокси при необходимости):
   ```env
   BOT_TOKEN=ваш_токен_от_BotFather
   # PROXY_URL=socks5://127.0.0.1:10808
   ```

5. **Запустите бота:**
   ```bash
   python main.py
   ```

---

## 💼 Покупка коммерческой лицензии и сотрудничество

Данный проект является коммерческим продуктом. Для приобретения полной версии, прав на коммерческое использование или заказа доработок свяжитесь с автором:
* **Автор:** [Гурулев Андрей / tg. @antbled]
* **Telegram / Канал:** [t.me/antbledby]

---

## 📄 Лицензия

Использование данного программного обеспечения регулируется файлом [LICENSE](LICENSE). Коммерческое использование и удаление упоминаний автора строго запрещены без письменного разрешения правообладателя.

# 📅 Planer Bot — Minimalist Task Planner & Notes in Telegram

A fast, clean, and clutter-free task planner built directly inside Telegram. Powered by an asynchronous **Python (aiogram 3 + SQLAlchemy)** stack featuring a **Single-Screen UI** and interactive in-message buttons (**Rich Messages / Bot API 10.3+**).

---

## ✨ Key Features

* **Single-Screen UI:** Zero chat clutter. All navigation, tab switching, and task completions happen inside a single dynamically updated message.
* **4 Planning Horizons:** Organize your goals across **Day**, **Week**, **Month**, and **Year**.
* **Zero-Click Instant Input:**
  * Plain text message — adds a task for **Today**.
  * `# text` — adds a task for the **Week**.
  * `@ text` — adds a task for the **Month**.
  * `? text` — saves an instant **Note**.
* **Smart Daily Digests:** Automated morning briefings (`09:00`) and evening summaries (`21:00`) tailored to each user's timezone.
* **Monetization-Ready Architecture:** Built-in Free/PRO tier limits, restricted premium sections, and modular structure ready for payment integration.

---

## 🛠 Tech Stack

* **Language:** Python 3.11+
* **Bot Framework:** aiogram 3.x (Rich Messages support)
* **Database:** SQLAlchemy 2.0 (Async) + aiosqlite (PostgreSQL-ready)
* **Background Jobs:** APScheduler

---

## 🚀 Quick Start

1. **Clone the repository:**
   ```bash
   git clone https://github.com
   cd planer-bot
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # Linux/macOS:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   Create a `.env` file in the root directory and add your bot token (and optional proxy):
   ```env
   BOT_TOKEN=your_bot_token_here
   # PROXY_URL=socks5://127.0.0.1:10808
   ```

5. **Run the bot:**
   ```bash
   python main.py
   ```

---

## 💼 Commercial License & Purchase

This software is a commercial product. To purchase the full source code, obtain a commercial license, or request custom development, please contact the author:
* **Author:** [Гурулев Андрей / tg. @antbled]
* **Telegram:** [t.me/antbledby]

---

## 📄 License

This project is licensed under the terms specified in the [LICENSE](LICENSE) file. Commercial use, resale, and removal of author attribution are strictly prohibited without prior written permission.
****
