
import telebot
from telebot import types
from flask import Flask
import threading
import os

TOKEN = "8209413653:AAEDaLidMiNFSI95iEV9KmR9y-m9K63bVvw"
CHANNEL_ID = "@Stellary2"

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

user_data = {}
post_ids = {}

def parse_review(text):
    lines = text.strip().split('\n')
    data = {"platform": None, "payment": None, "username": None, "description": "—"}

    for idx, line in enumerate(lines):
        line = line.strip()
        if line.startswith("1"):
            data["platform"] = line[2:].strip(". ").strip()
        elif line.startswith("2"):
            data["payment"] = line[2:].strip(". ").strip()
        elif line.startswith("3"):
            data["username"] = line[2:].strip(". ").strip()
        elif line.startswith("4"):
            data["description"] = "\n".join(l.strip("4. ").strip() for l in lines[idx:])
            break

    return data

@app.route("/")
def index():
    return "Bot is running!"

def run_flask():
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

@bot.message_handler(commands=['start'])
def start(message):
    user_data[message.chat.id] = {}
    bot.send_message(
        message.chat.id,
        "Напишите данные по примеру:\n"
        "1. Платформа\n"
        "2. Оплата\n"
        "3. Юзернейм\n"
        "4. Описание (необязательно)"
    )

@bot.message_handler(commands=['test'])
def test_send(message):
    try:
        bot.send_message(CHANNEL_ID, "Тестовое сообщение от бота ✅")
        bot.send_message(message.chat.id, "Сообщение успешно отправлено в канал!")
    except Exception as e:
        bot.send_message(message.chat.id, f"Ошибка при отправке в канал: {e}")

@bot.message_handler(func=lambda message: message.chat.id in user_data and message.chat.id not in post_ids)
def get_application(message):
    data = parse_review(message.text)

    if not data["platform"] or not data["payment"] or not data["username"]:
        bot.send_message(message.chat.id, "Ошибка! Заполните пункты 1, 2 и 3 обязательно.")
        return

    post_text = (
        "Stellary | Новое задание!\n\n"
        f"▸ Платформа: {data['platform']}\n"
        f"▸ Оплата: {data['payment']}\n"
        f"▸ Юзернейм: {data['username']}\n\n"
        f"Описание:\n{data['description']}"
    )

    try:
        sent_msg = bot.send_message(CHANNEL_ID, post_text)
        post_ids[message.chat.id] = sent_msg.message_id

        markup = types.InlineKeyboardMarkup()
        btn = types.InlineKeyboardButton("Закончить набор", callback_data="finish")
        markup.add(btn)

        bot.send_message(message.chat.id, "Заявка отправлена в канал ✅", reply_markup=markup)

    except Exception as e:
        bot.send_message(message.chat.id, f"Ошибка отправки в канал: {e}")

@bot.callback_query_handler(func=lambda call: call.data == "finish")
def finish_set(call):
    chat_id = call.message.chat.id
    msg_id = post_ids.get(chat_id)

    if msg_id:
        try:
            bot.edit_message_text(
                "🔒 Набор окончен, администратор выдаёт задания!\n"
                "Дождитесь следующего набора.",
                chat_id=CHANNEL_ID,
                message_id=msg_id
            )
            bot.send_message(chat_id, "Набор закончен.\nДля новой заявки нажмите /start")
            post_ids.pop(chat_id, None)
            user_data.pop(chat_id, None)
        except Exception as e:
            bot.send_message(chat_id, f"Ошибка при завершении набора: {e}")
    else:
        bot.send_message(chat_id, "Нет активной заявки для завершения.")

if __name__ == "__main__":
    # Запускаем Flask в отдельном потоке
    threading.Thread(target=run_flask).start()

    print("Бот запущен...")
    try:
        bot.infinity_polling()
    except KeyboardInterrupt:
        print("Бот остановлен вручную")
    except Exception as e:
        print(f"Ошибка: {e}")
