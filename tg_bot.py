import json
import logging
import os
import random

import redis
from dotenv import load_dotenv
from telegram import ReplyKeyboardMarkup, Update
from telegram.ext import (
    CallbackContext,
    CommandHandler,
    ConversationHandler,
    Filters,
    MessageHandler,
    Updater,
)

from check_answer import is_correct

logger = logging.getLogger(__name__)


GAME = range(1)


def start(update: Update, context: CallbackContext):
    """Обработчик команды /start"""
    custom_keyboard = [["Новый вопрос", "Сдаться"], ["Мой счёт"]]
    reply_markup = ReplyKeyboardMarkup(custom_keyboard)
    user = update.effective_user
    update.message.reply_text(
        "Я quiz-bot. Чтобы начать играть, нажмите «Новый вопрос»",
        reply_markup=reply_markup,
    )
    logger.info(f"Бот запущен пользователем с id: {user.id}")
    return GAME


def handle_new_question_request(update: Update, context: CallbackContext):
    """Обработчик выбора нового вопроса"""
    r = context.bot_data["redis"]
    if update.message.text == "Новый вопрос":
        key = f"tg_user_id:{update.effective_user.id}"
        logger.info(f"Пользователь {update.effective_user.id} запросил новый вопрос")
        item = random.choice(context.bot_data["questions"])
        r.set(key, json.dumps(item, ensure_ascii=False), ex=3600)
        update.message.reply_text(item["question"])
        return GAME


def handle_solution_attempt(update: Update, context: CallbackContext):
    """Обработчик ответа на текущий вопрос"""
    r = context.bot_data["redis"]
    key = f"tg_user_id:{update.effective_user.id}"
    current = json.loads(r.get(key))
    logger.info(
        f"Пользователь {update.effective_user.id} ответил: {update.message.text}"
    )
    if is_correct(update.message.text, current["answer"]):
        score_key = f"tg_user_id:{update.effective_user.id}:score"
        r.incr(score_key)
        update.message.reply_text(
            "Правильно! Поздравляю! Для следующего вопроса нажми «Новый вопрос»"
        )
        return GAME
    else:
        update.message.reply_text("Неправильно… Попробуешь ещё раз?")
        return GAME


def handle_give_up(update: Update, context: CallbackContext):
    """Обработчик кнопки 'Сдаться'"""
    r = context.bot_data["redis"]
    key = f"tg_user_id:{update.effective_user.id}"
    current = json.loads(r.get(key))
    if update.message.text == "Сдаться":
        logger.info(f"Пользователь {update.effective_user.id} сдался")
        update.message.reply_text(f"Ответ:\n {current['answer']}")
        item = random.choice(context.bot_data["questions"])
        r.set(key, json.dumps(item, ensure_ascii=False), ex=3600)
        update.message.reply_text(f"Новый вопрос:\n{item['question']}")
        return GAME


def handle_score(update: Update, context: CallbackContext):
    """Обработчик кнопки 'Мой счёт'"""
    r = context.bot_data["redis"]
    score_key = f"tg_user_id:{update.effective_user.id}:score"
    score = int(r.get(score_key) or 0)
    logger.info(f"Пользователь {update.effective_user.id} смотрит счёт")
    update.message.reply_text(f"Правильных ответов: {score}")
    return GAME


def main() -> None:
    """Запускает Telegram-бота"""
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

    tg_bot_token = os.getenv("TG_BOT_TOKEN")

    conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("start", start),
            MessageHandler(
                Filters.regex(r"^Новый вопрос$"), handle_new_question_request
            ),
        ],
        states={
            GAME: [
                MessageHandler(
                    Filters.regex(r"^Новый вопрос$"), handle_new_question_request
                ),
                MessageHandler(Filters.regex(r"^Сдаться$"), handle_give_up),
                MessageHandler(Filters.regex(r"^Мой счёт$"), handle_score),
                MessageHandler(
                    Filters.text & ~Filters.command, handle_solution_attempt
                ),
            ]
        },
        fallbacks=[CommandHandler("start", start)],
    )

    updater = Updater(tg_bot_token)
    dispatcher = updater.dispatcher
    dispatcher.bot_data["redis"] = r
    dispatcher.bot_data["questions"] = questions
    dispatcher.add_handler(conv_handler)

    updater.start_polling()

    updater.idle()


if __name__ == "__main__":
    main()
