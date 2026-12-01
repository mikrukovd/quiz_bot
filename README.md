# quiz_bot

Бот-викторина для Telegram и VK: присылает случайный вопрос, проверяет ответ и считает правильные ответы. Вопросы лежат в `questions.json`, текущий вопрос и счёт хранятся в Redis.

Боты:

- Telegram: https://t.me/dialog_flow_test_md_bot
- VK: https://vk.ru/club240564467

Требуется Python 3.10+ и Redis (адрес задаётся в `REDIS_URL`, по умолчанию `redis://localhost:6379/0`).

## Настройка `.env`

Создать в корне проекта файл `.env`:

```env
TG_BOT_TOKEN=123456:AA...
VK_GROUP_TOKEN=vk1.a....
QUESTIONS_FILE=questions.json
REDIS_URL=redis://localhost:6379/0
```

`QUESTIONS_FILE` необязателен: по умолчанию берётся `questions.json`.

## Запуск на Windows

Redis запускается в WSL, в отдельном окне:

```powershell
wsl -e redis-server
```

Затем в папке проекта:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python tg_bot.py
python vk_bot.py
```

Каждый бот запускается в своём окне терминала.

## Запуск на Linux

```bash
sudo apt install redis-server
sudo systemctl start redis-server

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python tg_bot.py
python vk_bot.py
```

Если systemd не используется, Redis запускается командой `redis-server` в отдельном окне. Каждый бот — тоже в своём окне.

## Как играть

**Telegram:** `/start`, затем кнопки «Новый вопрос», «Сдаться», «Мой счёт».

**VK:** сообщение «Начать», дальше те же кнопки. Ответ на вопрос отправляется обычным текстом.
## Цели проекта

Код написан в учебных целях — это урок в курсе по Python и веб-разработке на сайте [Devman](https://dvmn.org).