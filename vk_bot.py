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

from answers import is_correct

logger = logging.getLogger(__name__)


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
        if event.type == VkEventType.MESSAGE_NEW and event.to_me:
            text = event.text
            if text in ("Начать", "Start"):
                logger.info(f"Пользователь {event.user_id} запустил бота")
                vk.messages.send(
                    user_id=event.user_id,
                    random_id=get_random_id(),
                    message="Я quiz-bot. Чтобы начать играть, нажмите «Новый вопрос»",
                    keyboard=keyboard.get_keyboard(),
                )
            elif text == "Новый вопрос":
                key = f"vk_user_id:{event.user_id}"
                logger.info(f"Пользователь {event.user_id} запросил новый вопрос")
                item = random.choice(questions)
                r.set(key, json.dumps(item, ensure_ascii=False), ex=3600)
                vk.messages.send(
                    user_id=event.user_id,
                    random_id=get_random_id(),
                    message=item["question"],
                )
            elif text == "Сдаться":
                key = f"vk_user_id:{event.user_id}"
                logger.info(f"Пользователь {event.user_id} сдался")
                current = json.loads(r.get(key))
                vk.messages.send(
                    user_id=event.user_id,
                    random_id=get_random_id(),
                    message=f"Ответ:\n{current['answer']}",
                )
                item = random.choice(questions)
                r.set(key, json.dumps(item, ensure_ascii=False), ex=3600)
                vk.messages.send(
                    user_id=event.user_id,
                    random_id=get_random_id(),
                    message=f"Новый вопрос:\n{item['question']}",
                )
            elif text == "Мой счёт":
                score_key = f"vk_user_id:{event.user_id}:score"
                score = int(r.get(score_key) or 0)
                logger.info(f"Пользователь {event.user_id} смотрит счёт")
                vk.messages.send(
                    user_id=event.user_id,
                    random_id=get_random_id(),
                    message=f"Правильных ответов: {score}",
                )
            else:  # ожидает ответ на вопрос
                key = f"vk_user_id:{event.user_id}"
                current = json.loads(r.get(key))
                logger.info(f"Пользователь {event.user_id} ответил: {text}")
                if is_correct(text, current["answer"]):
                    score_key = f"vk_user_id:{event.user_id}:score"
                    r.incr(score_key)
                    vk.messages.send(
                        user_id=event.user_id,
                        random_id=get_random_id(),
                        message="Правильно! Поздравляю! Для следующего вопроса нажми «Новый вопрос»",
                    )
                else:
                    vk.messages.send(
                        user_id=event.user_id,
                        random_id=get_random_id(),
                        message="Неправильно… Попробуешь ещё раз?",
                    )


if __name__ == "__main__":
    main()
