import psycopg2
from aiogram import Bot, types, Dispatcher
from aiogram.utils.executor import start_webhook
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiogram.contrib.fsm_storage.memory import MemoryStorage
import os


class BotStates(StatesGroup):
    waitForContAnket = State()
    qq = State()
    completedtest = State()
    bdstr = State()

DB_NAME = ""
DB_USER = ""
DB_PASS = ""
DB_HOST = ""
DB_PORT = ""
conn = psycopg2.connect(database=DB_NAME, user=DB_USER,
                        password=DB_PASS, host=DB_HOST, port=DB_PORT)
bot = Bot(token='')

dp = Dispatcher(bot, storage=MemoryStorage())

async def check_db():
    global conn
    if conn.closed != 0:
        print("Opening conn")
        conn = psycopg2.connect(database=DB_NAME, user=DB_USER,
                                password=DB_PASS, host=DB_HOST, port=DB_PORT)
        conn.cursor()

@dp.message_handler(commands=['bdcommandstart'], state="*")
async def cmd_bd(message: types.Message):
    await check_db()

    cur.execute("SELECT COUNT(id) FROM admins WHERE userID='" + str(message.from_user.id) + "'")
    if cur.fetchall()[0][0] != 0:
        poll_keyboard = types.ReplyKeyboardRemove()
        await message.answer("Напиши команду", reply_markup=poll_keyboard)
        await BotStates.bdstr.set()

@dp.message_handler(content_types=['text'], state=BotStates.bdstr)
async def cmd_bdstr(message: types.Message):
    await check_db()

    cur.execute("SELECT COUNT(id) FROM admins WHERE userID='" + str(message.from_user.id) + "'")
    if str(message.text) != 'skip':
        if cur.fetchall()[0][0] != 0:
            cur.execute(str(message.text))
            conn.commit()
    conn.cursor()
    poll_keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    poll_keyboard.insert(types.KeyboardButton(text="Поделиться номер телефона", request_contact=True))
    await message.answer("Нажмите пожалуйста на кнопку внизу и поделитесь номером телефона для прохожение теста",
                         reply_markup=poll_keyboard)
    await BotStates.waitForContAnket.set()


@dp.message_handler(commands=['imposiblerestart51'], state="*")
async def cmd_restart(message: types.Message):
    await check_db()

    cur.execute("SELECT COUNT(id) FROM admins WHERE userID='" + str(message.from_user.id) + "'")
    if cur.fetchall()[0][0] != 0:
        cur.execute("DELETE FROM itcup where userid='" + str(message.from_user.id) + "'")
        conn.commit()
        cur.execute("DELETE FROM currenttest2 where userid='" + str(message.from_user.id) + "'")
        conn.commit()
        poll_keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
        poll_keyboard.insert(types.KeyboardButton(text="Поделиться номер телефона", request_contact=True))
        await message.answer("Нажмите пожалуйста на кнопку внизу и поделитесь номером телефона для прохожение теста", reply_markup=poll_keyboard)
        await BotStates.waitForContAnket.set()

@dp.message_handler(commands=['start'])
async def cmd_start(message: types.Message):
    await check_db()

    poll_keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    poll_keyboard.insert(types.KeyboardButton(text="Поделиться номер телефона", request_contact=True))
    await message.answer("Нажмите пожалуйста на кнопку внизу и поделитесь номером телефона для прохожение теста", reply_markup=poll_keyboard)
    await BotStates.waitForContAnket.set()

@dp.message_handler(content_types=['text'], state=BotStates.waitForContAnket)
async def send_text(message: types.Message):
    await check_db()

    poll_keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    poll_keyboard.insert(types.KeyboardButton(text="Отправить номер телефона", request_contact=True))
    await message.answer("Пожалуйста, нажмите на кнопку", reply_markup=poll_keyboard)
    await BotStates.waitForContAnket.set()

@dp.message_handler(content_types=['contact'], state=BotStates.waitForContAnket)
async def get_contact(message: types.Message):
    await check_db()

    if message.from_user.id == message.contact.user_id:
        phoneNum = message.contact.phone_number
        if phoneNum[0] == '+':
            phoneNum = phoneNum[1:]
        cur.execute("SELECT COUNT(id) FROM itcup WHERE phone='" + phoneNum + "'")
        if cur.fetchall()[0][0] == 0:
            cur.execute("INSERT INTO itcup (phone,userid) VALUES('" + phoneNum + "','" + str(
                message.from_user.id) + "');")
            conn.commit()
            await message.answer('Ваш контакт успешно привязан! Удачного теста!')
            cur.execute("SELECT ph1 FROM testqst")
            phUrl = cur.fetchall()[0][0]
            if phUrl != '-':
                await bot.send_photo(chat_id=message.chat.id, photo=phUrl)
            cur.execute("INSERT INTO currenttest2 (userid,numq) VALUES ('" + str(message.from_user.id) + "',1)")
            conn.commit()
            cur.execute("SELECT a1 FROM testqst")
            poll_keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
            answers = cur.fetchall()[0][0].split("|")
            if len(answers) == 2:
                poll_keyboard.add(answers[0])
                poll_keyboard.add(answers[1])
            elif len(answers) == 3:
                poll_keyboard.add(answers[0])
                poll_keyboard.add(answers[1])
                poll_keyboard.add(answers[2])
            elif len(answers) == 4:
                poll_keyboard.add(answers[0])
                poll_keyboard.insert(answers[1])
                poll_keyboard.add(answers[2])
                poll_keyboard.insert(answers[3])
            elif len(answers) == 5:
                poll_keyboard.add(answers[0])
                poll_keyboard.insert(answers[1])
                poll_keyboard.add(answers[2])
                poll_keyboard.insert(answers[3])
                poll_keyboard.add(answers[4])
            cur.execute("SELECT q1 FROM testqst")
            await message.answer(cur.fetchall()[0][0], reply_markup=poll_keyboard)
            await BotStates.qq.set()
        else:
            cur.execute("DELETE FROM currenttest2 WHERE userid='" + str(message.from_user.id) + "';")
            conn.commit()
            poll_keyboard = types.ReplyKeyboardRemove()
            await message.answer('Вы уже проходили этот тест!', reply_markup=poll_keyboard)
            await BotStates.completedtest.set()
    else:
        cur.execute("DELETE FROM currenttest2 WHERE userid='" + str(message.from_user.id) + "';")
        conn.commit()
        await message.answer('Вы пытаетесь отправить не свой аккаунт!')
        await BotStates.waitForContAnket.set()

@dp.message_handler(content_types=['text'], state=BotStates.qq)
async def send_text(message: types.Message):
    await check_db()

    cur.execute("SELECT numq FROM currenttest2 WHERE userid='" + str(message.from_user.id) + "'")
    currentq = cur.fetchall()[0][0]
    cur.execute("SELECT a" + str(currentq) + " FROM testqst")
    poll_keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    pressed_cmd = False
    for i in cur.fetchall()[0][0].split("|"):
        if message.text == str(i):
            pressed_cmd = True
    if pressed_cmd:
        cur.execute(
            "UPDATE itcup SET q" + str(currentq) + "='" + message.text + "' WHERE userid='" + str(
                message.from_user.id) + "';")
        conn.commit()
        cur.execute("SELECT qtyqst FROM testqst")
        if int(cur.fetchall()[0][0]) == int(currentq):
            cur.execute("DELETE FROM currenttest2 WHERE userid='" + str(message.from_user.id) + "';")
            conn.commit()
            cur.execute("SELECT qtyqst FROM testqst")
            qtyRight = 0
            qtyqst=int(cur.fetchall()[0][0])
            for i in range(1, qtyqst+1):
                cur.execute("SELECT q"+str(i)+" FROM itcup WHERE userid='"+str(message.from_user.id)+"'")
                userAns = cur.fetchall()[0][0]
                cur.execute("SELECT righta"+str(i)+" FROM testqst")
                rightAns=cur.fetchall()[0][0]
                if str(userAns) == str(rightAns):
                    qtyRight += 1
            cur.execute("UPDATE itcup SET rightq="+str(qtyRight)+" WHERE userid='"+str(message.from_user.id)+"'")
            conn.commit()
            poll_keyboard = types.ReplyKeyboardRemove()
            if qtyRight == 1:
                ans = " правильный ответ"
            elif qtyRight <= 4 and qtyRight != 0:
                ans = " правильных ответа"
            else:
                ans = " правильных ответов"
            await message.answer("Спасибо за пройденный тест! У вас " + str(qtyRight) + ans, reply_markup=poll_keyboard)
            await BotStates.completedtest.set()
        else:
            currentq += 1
            cur.execute("SELECT ph" + str(currentq) + " FROM testqst")
            phUrl = cur.fetchall()[0][0]
            if phUrl != '-':
                await bot.send_photo(chat_id=message.chat.id, photo=phUrl)
            cur.execute("UPDATE currenttest2 SET numq=" + str(currentq) + " WHERE userid='" + str(message.from_user.id) + "'")
            cur.execute("SELECT a" + str(currentq) + " FROM testqst")
            poll_keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
            answers = cur.fetchall()[0][0].split("|")
            if len(answers) == 2:
                poll_keyboard.add(answers[0])
                poll_keyboard.add(answers[1])
            elif len(answers) == 3:
                poll_keyboard.add(answers[0])
                poll_keyboard.add(answers[1])
                poll_keyboard.add(answers[2])
            elif len(answers) == 4:
                poll_keyboard.add(answers[0])
                poll_keyboard.insert(answers[1])
                poll_keyboard.add(answers[2])
                poll_keyboard.insert(answers[3])
            elif len(answers) == 5:
                poll_keyboard.add(answers[0])
                poll_keyboard.insert(answers[1])
                poll_keyboard.add(answers[2])
                poll_keyboard.insert(answers[3])
                poll_keyboard.add(answers[4])
            cur.execute("SELECT q" + str(currentq) + " FROM testqst")
            await message.answer(cur.fetchall()[0][0], reply_markup=poll_keyboard)
            await BotStates.qq.set()
    else:
        await message.answer("Нажмите пожалуйста на кнопку", reply_markup=poll_keyboard)
        await BotStates.qq.set()

# webhook settings
WEBHOOK_HOST = 'https://tgbotpbu.herokuapp.com'
WEBHOOK_PATH = '/'
WEBHOOK_URL = f"{WEBHOOK_HOST}{WEBHOOK_PATH}"

# webserver settings
#WEBAPP_HOST = 'localhost'  # or ip
WEBAPP_PORT = os.getenv('PORT')

async def on_startup(dp):
    await bot.set_webhook(WEBHOOK_URL)

async def on_shutdown(dp):
    await bot.delete_webhook()
    #await dp.storage.close()
    #await dp.storage.wait_closed()

if __name__ == '__main__':
    cur = conn.cursor()
    #.start_polling(dp, skip_updates=True)
    start_webhook(
        dp,
        WEBHOOK_PATH,
        on_startup=on_startup,
        on_shutdown=on_shutdown,
        skip_updates=True,
        host="0.0.0.0",
        port=WEBAPP_PORT,
    )