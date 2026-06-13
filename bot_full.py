import asyncio
import os
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message, KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 1358445801

class OrderState(StatesGroup):
    service = State()
    from_address = State()
    to_address = State()
    details = State()
    phone = State()

router = Router()

# Кнопки выбора услуги
service_kb = ReplyKeyboardMarkup(keyboard=[
    [KeyboardButton(text="🚕 Поездка"), KeyboardButton(text="📦 Груз")]
], resize_keyboard=True)

# Кнопка геолокации
location_kb = ReplyKeyboardMarkup(keyboard=[
    [KeyboardButton(text="📍 Отправить геолокацию", request_location=True)],
    [KeyboardButton(text="✏️ Написать адрес вручную")]
], resize_keyboard=True)

# Кнопка отмены
cancel_kb = ReplyKeyboardMarkup(keyboard=[
    [KeyboardButton(text="❌ Отменить заказ")]
], resize_keyboard=True)

@router.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(OrderState.service)
    await message.answer(
        "🚗 Добро пожаловать в Go Sokuluk Avto!\nВыберите услугу:",
        reply_markup=service_kb
    )

@router.message(F.text == "❌ Отменить заказ")
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Заказ отменён. Напишите /start чтобы начать заново.",
                         reply_markup=ReplyKeyboardRemove())

@router.message(OrderState.service)
async def get_service(message: Message, state: FSMContext):
    await state.update_data(service=message.text)
    await state.set_state(OrderState.from_address)
    await message.answer("📍 Откуда вас забрать?\nОтправьте геолокацию или напишите адрес:",
                         reply_markup=location_kb)

@router.message(OrderState.from_address, F.location)
async def get_from_location(message: Message, state: FSMContext):
    lat = message.location.latitude
    lon = message.location.longitude
    await state.update_data(from_address=f"📍 Геолокация: {lat}, {lon}")
    await state.set_state(OrderState.to_address)
    await message.answer("🎯 Куда ехать? Напишите адрес назначения:",
                         reply_markup=cancel_kb)

@router.message(OrderState.from_address, F.text)
async def get_from_text(message: Message, state: FSMContext):
    await state.update_data(from_address=message.text)
    await state.set_state(OrderState.to_address)
    await message.answer("🎯 Куда ехать?", reply_markup=cancel_kb)

@router.message(OrderState.to_address)
async def get_to(message: Message, state: FSMContext):
    await state.update_data(to_address=message.text)
    await state.set_state(OrderState.details)
    await message.answer("👥 Сколько пассажиров или какой груз?")

@router.message(OrderState.details)
async def get_details(message: Message, state: FSMContext):
    await state.update_data(details=message.text)
    await state.set_state(OrderState.phone)

    phone_kb = ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="📞 Отправить номер", request_contact=True)]
    ], resize_keyboard=True)
    await message.answer("📞 Номер телефона?", reply_markup=phone_kb)

@router.message(OrderState.phone)
async def get_phone(message: Message, state: FSMContext):
    if message.contact:
        phone = message.contact.phone_number
    else:
        phone = message.text

    await state.update_data(phone=phone)
    data = await state.get_data()

    text = (
        f"🚨 Новый заказ!\n\n"
        f"Услуга: {data.get('service')}\n"
        f"📍 Откуда: {data.get('from_address')}\n"
        f"🎯 Куда: {data.get('to_address')}\n"
        f"👥 Детали: {data.get('details')}\n"
        f"📞 Телефон: {phone}\n"
        f"👤 Username: @{message.from_user.username}"
    )

    await message.bot.send_message(ADMIN_ID, text)
    await message.answer("✅ Заказ принят! Водитель скоро свяжется с вами.",
                         reply_markup=ReplyKeyboardRemove())
    await state.clear()

async def main():
    bot = Bot(BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
