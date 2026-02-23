import asyncio
import logging
import re
import os
from urllib.parse import quote

import requests
from aiogram import Bot, Dispatcher, F
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton,
    BotCommand, MenuButtonCommands
)
from aiogram.filters import CommandStart

# --- Конфигурация ---
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
IRON_SESSION = os.getenv("IRON_SESSION", "YOUR_IRON_SESSION_COOKIE_HERE")
SUBSCRIPTION_ID = os.geteven("SUBSCRIPTION_ID", "YOUR_SUBSCRIPTION_ID_HERE")

REDIRECT_BASE = os.getenv("REDIRECT_BASE", "https://vpn.jeckauto.ru")
COUNTRIES = {
    "fastest": "🚀 Самая быстрая",
    "whitelist": "🏳️ Белые списки #1",
    "whitelist-2": "🏳️ Белые списки #2",
}

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# --- OKVpn API ---
def get_access_token():
    resp = requests.get(
        "https://lk.okvpn.io",
        headers={
            "Cookie": f"iron-session={IRON_SESSION}",
            "RSC": "1",
        }
    )
    match = re.search(r'"accessToken":"([^"]+)"', resp.text)
    if not match:
        raise Exception("Не удалось получить accessToken")
    return match.group(1)


def generate_key(country="fastest"):
    token = get_access_token()
    resp = requests.post(
        "https://api.okvpn.io/key/v2",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
            "X-Origin": "lk",
            "X-Project-Id": "okvpn",
        },
        json={
            "country": country,
            "protocol": "vless",
            "subscriptionId": SUBSCRIPTION_ID,
        }
    )
    return resp.json()


# --- Хэндлеры ---
@dp.message(CommandStart())
async def cmd_start(message: Message):
    # Удаляем сообщение пользователя (/start)
    try:
        await message.delete()
    except Exception:
        pass

    buttons = [
        [InlineKeyboardButton(text=name, callback_data=f"country:{cid}")]
        for cid, name in COUNTRIES.items()
    ]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer("🔑 Выберите сервер:", reply_markup=keyboard)


@dp.callback_query(F.data.startswith("country:"))
async def on_country_selected(callback: CallbackQuery):
    country = callback.data.split(":")[1]
    country_name = COUNTRIES.get(country, country)

    await callback.answer()

    # Заменяем меню выбора на "Генерирую..."
    try:
        await callback.message.edit_text(f"⏳ Генерирую ключ ({country_name})...")
    except Exception:
        pass

    try:
        result = generate_key(country)
    except Exception as e:
        await callback.message.edit_text(f"❌ Ошибка: {e}")
        return

    if "key" not in result:
        error = result.get("msg", "Неизвестная ошибка")
        await callback.message.edit_text(f"❌ {error}")
        return

    key = result["key"]
    encoded_key = quote(key, safe="")

    hiddify_url = f"{REDIRECT_BASE}/r?app=hiddify&key={encoded_key}"
    v2raytun_url = f"{REDIRECT_BASE}/r?app=v2raytun&key={encoded_key}"

    text = (
        f"✅ Ключ готов ({country_name})\n\n"
        f"<code>{key}</code>\n\n"
        f"👆 Нажмите на ключ чтобы скопировать\n\n"
        f"💡 Если импорт не сработал — скопируйте ключ и вставьте через «Буфер обмена» в приложении"
    )

    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📱 Hiddify (Android)", url=hiddify_url)],
        [InlineKeyboardButton(text="🍏 v2RayTun (iOS)", url=v2raytun_url)],
        [InlineKeyboardButton(text="🖥 Hiddify (Windows)", url=hiddify_url)],
    ])

    # Заменяем "Генерирую..." на результат
    await callback.message.edit_text(
        text, parse_mode="HTML", reply_markup=buttons, disable_web_page_preview=True
    )


# --- Запуск ---
async def main():
    # Устанавливаем кнопку меню /start
    await bot.set_my_commands([
        BotCommand(command="start", description="🔑 Получить VPN ключ")
    ])
    await bot.set_chat_menu_button(menu_button=MenuButtonCommands())

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
