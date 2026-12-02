import json
import logging
import os
import random

import redis
import vk_api
from dotenv import load_dotenv
from vk_api.keyboard import VkKeyboard
from vk_api.longpoll import VkEventType, VkLongPoll
from vk_api.utils import get_random_id

from check_answer import is_correct

logger = logging.getLogger(__name__)


def send_message(vk, user_id, text, keyboard=None):
    """Отправляет сообщение, при необходимости с клавиатурой"""
    params = {
        "user_id": user_id,
        "random_id": get_random_id(),
        "message": text,
    }
    if keyboard is not None:
        params["keyboard"] = keyboard.get_keyboard()
    vk.messages.send(**params)


def handle_start(vk, user_id, keyboard):
    """Обработчик команды 'Начать'"""
    logger.info(f"Пользователь {user_id} запустил бота")
    send_message(
        vk,
        user_id,
        "Я quiz-bot. Чтобы начать играть, нажмите «Новый вопрос»",
        keyboard,
    )


def handle_new_question(r, vk, user_id, questions):
    """Обработчик кнопки 'Новый вопрос'"""
    key = f"vk_user_id:{user_id}"
    logger.info(f"Пользователь {user_id} запросил новый вопрос")
    item = random.choice(questions)
    r.set(key, json.dumps(item, ensure_ascii=False), ex=3600)
    send_message(vk, user_id, item["question"])


def handle_give_up(r, vk, user_id, questions):
    """Обработчик кнопки 'Сдаться'"""
    key = f"vk_user_id:{user_id}"
    logger.info(f"Пользователь {user_id} сдался")
    current = json.loads(r.get(key))
    send_message(vk, user_id, f"Ответ:\n{current['answer']}")
    item = random.choice(questions)
    r.set(key, json.dumps(item, ensure_ascii=False), ex=3600)
    send_message(vk, user_id, f"Новый вопрос:\n{item['question']}")


def handle_score(r, vk, user_id):
    """Обработчик кнопки 'Мой счёт'"""
    score_key = f"vk_user_id:{user_id}:score"
    score = int(r.get(score_key) or 0)
    logger.info(f"Пользователь {user_id} смотрит счёт")
    send_message(vk, user_id, f"Правильных ответов: {score}")


def handle_answer(r, vk, user_id, text):
    """Обработчик ответа на текущий вопрос"""
    key = f"vk_user_id:{user_id}"
    current = json.loads(r.get(key))
    logger.info(f"Пользователь {user_id} ответил: {text}")
    if is_correct(text, current["answer"]):
        score_key = f"vk_user_id:{user_id}:score"
        r.incr(score_key)
        send_message(
            vk,
            user_id,
            "Правильно! Поздравляю! Для следующего вопроса нажми «Новый вопрос»",
        )
    else:
        send_message(vk, user_id, "Неправильно… Попробуешь ещё раз?")


def main():
    """Запускает VK-бота"""
    load_dotenv()

    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO,
    )
    r = redis.Redis.from_url(
        os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        legacy_responses=False,
        decode_responses=True,
    )
    questions_file = os.getenv("QUESTIONS_FILE", "questions.json")
    with open(questions_file, encoding="utf-8") as f:
        questions = json.load(f)
    vk_session = vk_api.VkApi(token=os.getenv("VK_GROUP_TOKEN"))
    vk = vk_session.get_api()
    longpoll = VkLongPoll(vk_session)

    keyboard = VkKeyboard()
    keyboard.add_button("Новый вопрос")
    keyboard.add_button("Сдаться")
    keyboard.add_line()
    keyboard.add_button("Мой счёт")

    for event in longpoll.listen():
        if event.type != VkEventType.MESSAGE_NEW or not event.to_me:
            continue
        text = event.text
        if text in ("Начать", "Start"):
            handle_start(vk, event.user_id, keyboard)
        elif text == "Новый вопрос":
            handle_new_question(r, vk, event.user_id, questions)
        elif text == "Сдаться":
            handle_give_up(r, vk, event.user_id, questions)
        elif text == "Мой счёт":
            handle_score(r, vk, event.user_id)
        else:
            handle_answer(r, vk, event.user_id, text)


if __name__ == "__main__":
    main()
