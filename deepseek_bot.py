#!/usr/bin/env python3
# deepseek_bot.py — Telegram-бот, отвечает через DeepSeek API
# pip install aiogram aiohttp python-dotenv

import os
import asyncio
import aiohttp
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from aiogram.filters import CommandStart

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")

if not BOT_TOKEN or not DEEPSEEK_API_KEY:
    raise SystemExit("Нужны BOT_TOKEN и DEEPSEEK_API_KEY в .env / Environment")

bot = Bot(BOT_TOKEN)
dp = Dispatcher()

SYSTEM_PROMPT = (
    "Ты — дружелюбный собеседник в Telegram. Отвечай по-русски, коротко и по делу. "
    "Не используй канцелярит. Если нужен контекст — задай один уточняющий вопрос."
)

history = {}

async def ask_deepseek(user_id: int, text: str) -> str:
    msgs = history.setdefault(user_id, [])
    msgs.append({"role": "user", "content": text})
    msgs[:] = msgs[-12:]

    payload = {
        "model": "deepseek-chat",
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + msgs,
        "temperature": 0.7,
        "max_tokens": 700,
    }
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }
    try:
        async with aiohttp.ClientSession() as s:
            async with s.post(
                "https://api.deepseek.com/chat/completions",
                json=payload, headers=headers, timeout=60,
            ) as r:
                data = await r.json()
                if r.status != 200:
                    return f"Ошибка DeepSeek: {data}"
                answer = data["choices"][0]["message"]["content"].strip()
                msgs.append({"role": "assistant", "content": answer})
                return answer
    except Exception as e:
        return f"Ошибка связи с DeepSeek: {e}"

@dp.message(CommandStart())
async def cmd_start(message: Message):
    history.pop(message.from_user.id, None)
    await message.answer("Привет! Я на связи. О чём поговорим?")

@dp.message(F.text)
async def on_text(message: Message):
    await bot.send_chat_action(message.chat.id, "typing")
    answer = await ask_deepseek(message.from_user.id, message.text)
    await message.answer(answer)

async def main():
    print("[*] DeepSeek-бот запущен")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())