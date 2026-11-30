import asyncio
import aiohttp

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from database.db import (
    init_db,
    get_user_status,
    add_user,
    update_user_status,
    get_user
)
from bot.data import token as TOKEN, ADMIN_ID


dp = Dispatcher()

#ADMIN
def is_admin(telegram_id):
    return telegram_id in ADMIN_ID

#ACCESS
async def has_access(telegram_id, message):
    if is_admin(telegram_id):
        return True
    status = get_user_status(telegram_id)
    if not(status):
        await message.answer("Пройдите регистрацию, для этого введите команду /start")
        return False
    if status == "approved":
        return True
    if status == "pending":
        await message.answer(
            "⏳ Заявка уже отправлена.\n"
            "Ожидай решения администратора."
        )
    return False

check_text = (
        "💧 <b>WATERCOUNTER</b>\n\n"
        "Текущие показания счётчика:\n\n"
        "📊 Объём: <b>125.43 л</b>\n"
        "🚰 Расход: <b>0.00 л/мин</b>\n"
        "🟢 Статус: Тестовые данные"
        )

async def notify_admins(bot, user_id):
    user = await get_user(user_id)
    if user is None:
        return

    telegram_id, username, first_name, status = user

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Разрешить",
                    callback_data=f"approve:{telegram_id}"
                ),
                InlineKeyboardButton(
                    text="Отклонить",
                    callback_data=f"reject:{telegram_id}"
                )
            ]
        ]
    )

    username_text = f"@{username}" if username else "Не указан"

    text = (
        "🆕 <b>Новая заявка WATERCOUNTER</b>\n\n"
        f"Имя: {first_name}\n"
        f"Username: {username_text}\n"
        f"Telegram ID: <code>{telegram_id}</code>\n\n"
        "Разрешить доступ?"
    )

    for admin_id in ADMIN_ID:
        await bot.send_message(
            admin_id,
            text,
            parse_mode="HTML",
            reply_markup=keyboard
        )

#GET 
async def get_reading_from_server():
    url = "http://127.0.0.1:5000/api/reading"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            response.raise_for_status()
            data = await response.json()
            return data

# /start
@dp.message(CommandStart())
async def start_handler(message: Message, bot):
    user_id = message.from_user.id

    if is_admin(user_id):
        await message.answer("Привет, администратор!\n\n" )
        return

    status = await get_user_status(user_id)

    if status == "approved":
        await message.answer(f"Крутой прикид, {message.from_user.first_name}!\n\n" )
        return
    if status == "pending":
        await message.answer(
            "⏳ Заявка уже отправлена.\n"
            "Ожидай решения администратора."
        )
        return
    if status == "rejected":
        await message.answer(
            "⛔ Отказано в доступе."
        )
        return
    await add_user(
        telegram_id=user_id,
        username=message.from_user.username,
        first_name=message.from_user.first_name
    )

    await notify_admins(bot, user_id)
    await message.answer(
        "📝 Заявка на доступ отправлена!\n\n"
        "Ожидай решения администратора."
    )

#APPROVE/REJECT
@dp.callback_query(F.data.startswith("approve:"))
async def approve_handler(callback: CallbackQuery, bot: Bot):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return

    user_id = int(callback.data.split(":")[1])
    if await get_user_status(user_id) != "pending":
        await callback.answer(
            "Заявка уже обработана",
            show_alert=True
        )
        return

    await update_user_status(user_id, "approved")

    await bot.send_message(
        user_id,
        "✅ Заявка одобрена!\n\n"
        "Отправь /start."
    )

    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer("Пользователь одобрен")

@dp.callback_query(F.data.startswith("reject:"))
async def reject_handler(callback: CallbackQuery, bot: Bot):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return

    user_id = int(callback.data.split(":")[1])
    if await get_user_status(user_id) != "pending":
        await callback.answer(
            "Заявка уже обработана",
            show_alert=True
        )
        return

    await update_user_status(user_id, "rejected")

    await bot.send_message(
        user_id,
        "❌ Заявка отклонена."
    )

    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer("Пользователю отказано")

# /check
@dp.message(Command("check"))
async def start_handler(message: Message):

    if not await has_access(message.from_user.id, message):
        return

    try:
        data = await get_reading_from_server()
        await message.answer(
            "💧 <b>WATERCOUNTER</b>\n\n"
            f"📊 Объём: <b>{data["volume"]} л</b>\n"
            f"🚰 Расход: <b>{data["flow"]} л/мин</b>\n"
            f"🟢Статус: <b>{data["status"]}</b>",
            parse_mode="HTML"
                )
    except aiohttp.ClientError as error:
        print(f"Ошибка соединения с сервером: {repr(error)}")

        await message.answer(
            "⚠️ Не удалось связаться с сервером."
            )

async def main():
    await init_db()
    bot = Bot(token=TOKEN)

    print("WATERCOUNTER bot запущен!")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
