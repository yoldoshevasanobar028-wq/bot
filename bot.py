import sqlite3
from datetime import datetime

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

TOKEN = "8244764695:AAFeFQEuEDfESKl1JVewGqcC8duKd1Ne1iY"

keyboard = [
    ["Schedule", "Resources"],
    ["Add Task", "My Tasks"],
    ["Add Reminder", "My Reminders"],
    ["About", "Help"],
]
reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

DB_NAME = "study_helper.db"


def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            task_text TEXT,
            status TEXT DEFAULT 'pending',
            created_at TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            chat_id INTEGER,
            reminder_text TEXT,
            remind_at TEXT,
            sent INTEGER DEFAULT 0
        )
    """)

    conn.commit()
    conn.close()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Assalomu alaykum!\n\n"
        "Study Helper Bot ga xush kelibsiz.\n"
        "Men sizga topshiriqlarni saqlash, dars jadvalini ko‘rish va eslatma qo‘yishda yordam beraman.\n\n"
        "Quyidagi buyruqlardan foydalaning:\n"
        "/help - yordam\n"
        "/schedule - dars jadvali\n"
        "/resources - foydali havolalar\n"
        "/addtask Matematika uyga vazifa\n"
        "/tasks - topshiriqlar ro‘yxati\n"
        "/done 1 - topshiriqni bajarildi deb belgilash\n"
        "/remind 2026-03-15 18:30 | Kitob o‘qish\n"
        "/myreminders - eslatmalar ro‘yxati",
        reply_markup=reply_markup
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Bot buyruqlari:\n\n"
        "/start - botni ishga tushirish\n"
        "/help - yordam\n"
        "/about - bot haqida\n"
        "/schedule - dars jadvali\n"
        "/resources - foydali havolalar\n"
        "/addtask matn - yangi topshiriq qo‘shish\n"
        "/tasks - topshiriqlar ro‘yxati\n"
        "/done id - topshiriqni bajarildi qilish\n"
        "/remind YYYY-MM-DD HH:MM | matn - eslatma qo‘yish\n"
        "/myreminders - eslatmalar ro‘yxati"
    )


async def about(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Bu bot talabalar uchun yaratilgan Study Helper Bot.\n"
        "Muallif: Sanobar\n"
        "Bot topshiriqlarni saqlaydi, dars jadvalini ko‘rsatadi va eslatma yuboradi."
    )


async def schedule(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Bugungi darslar:\n\n"
        "1. Matematika - 09:00\n"
        "2. Ingliz tili - 11:00\n"
        "3. Dasturlash - 14:00"
    )


async def resources(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Foydali saytlar:\n\n"
        "Python docs:\n"
        "https://docs.python.org\n\n"
        "W3Schools:\n"
        "https://www.w3schools.com\n\n"
        "Stack Overflow:\n"
        "https://stackoverflow.com"
    )


async def add_task(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "Topshiriq matnini yozing.\n\n"
            "Masalan:\n"
            "/addtask Matematika uyga vazifa"
        )
        return

    task_text = " ".join(context.args)
    user_id = update.effective_user.id
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO tasks (user_id, task_text, created_at) VALUES (?, ?, ?)",
        (user_id, task_text, created_at)
    )
    conn.commit()
    conn.close()

    await update.message.reply_text(f"Topshiriq saqlandi:\n{task_text}")


async def list_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "SELECT id, task_text, status FROM tasks WHERE user_id = ? ORDER BY id DESC",
        (user_id,)
    )
    tasks = cur.fetchall()
    conn.close()

    if not tasks:
        await update.message.reply_text("Sizda hali topshiriqlar yo‘q.")
        return

    text = "Sizning topshiriqlaringiz:\n\n"
    for task_id, task_text, status in tasks:
        belgi = "✅" if status == "done" else "📌"
        text += f"{belgi} ID: {task_id} | {task_text}\n"

    text += "\nBajarilgan qilish uchun: /done id"
    await update.message.reply_text(text)


async def done_task(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Masalan: /done 1")
        return

    try:
        task_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID raqam bo‘lishi kerak. Masalan: /done 1")
        return

    user_id = update.effective_user.id

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "UPDATE tasks SET status = 'done' WHERE id = ? AND user_id = ?",
        (task_id, user_id)
    )
    conn.commit()

    if cur.rowcount == 0:
        conn.close()
        await update.message.reply_text("Bunday topshiriq topilmadi.")
        return

    conn.close()
    await update.message.reply_text(f"Topshiriq bajarildi deb belgilandi. ID: {task_id}")


async def add_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    full_text = update.message.text.replace("/remind", "", 1).strip()

    if "|" not in full_text:
        await update.message.reply_text(
            "Format noto‘g‘ri.\n\n"
            "To‘g‘ri ko‘rinish:\n"
            "/remind 2026-03-15 18:30 | Kitob o‘qish"
        )
        return

    date_part, reminder_text = full_text.split("|", 1)
    date_part = date_part.strip()
    reminder_text = reminder_text.strip()

    try:
        remind_dt = datetime.strptime(date_part, "%Y-%m-%d %H:%M")
    except ValueError:
        await update.message.reply_text(
            "Sana formati noto‘g‘ri.\n"
            "To‘g‘ri format:\n"
            "YYYY-MM-DD HH:MM"
        )
        return

    if remind_dt <= datetime.now():
        await update.message.reply_text("Eslatma vaqti hozirgi vaqtdan keyin bo‘lishi kerak.")
        return

    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO reminders (user_id, chat_id, reminder_text, remind_at) VALUES (?, ?, ?, ?)",
        (user_id, chat_id, reminder_text, remind_dt.strftime("%Y-%m-%d %H:%M"))
    )
    conn.commit()
    conn.close()

    await update.message.reply_text(
        f"Eslatma saqlandi.\n\n"
        f"Vaqt: {remind_dt.strftime('%Y-%m-%d %H:%M')}\n"
        f"Matn: {reminder_text}"
    )


async def list_reminders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "SELECT id, reminder_text, remind_at, sent FROM reminders WHERE user_id = ? ORDER BY remind_at",
        (user_id,)
    )
    reminders = cur.fetchall()
    conn.close()

    if not reminders:
        await update.message.reply_text("Sizda hali eslatmalar yo‘q.")
        return

    text = "Sizning eslatmalaringiz:\n\n"
    for reminder_id, reminder_text, remind_at, sent in reminders:
        holat = "✅ yuborilgan" if sent == 1 else "⏳ kutilmoqda"
        text += f"ID: {reminder_id} | {remind_at} | {reminder_text} | {holat}\n"

    await update.message.reply_text(text)


async def check_reminders(context: ContextTypes.DEFAULT_TYPE):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "SELECT id, chat_id, reminder_text, remind_at FROM reminders WHERE remind_at <= ? AND sent = 0",
        (now_str,)
    )
    due_reminders = cur.fetchall()

    for reminder_id, chat_id, reminder_text, remind_at in due_reminders:
        await context.bot.send_message(
            chat_id=chat_id,
            text=(
                "⏰ Eslatma!\n\n"
                f"Vaqt: {remind_at}\n"
                f"Matn: {reminder_text}"
            )
        )
        cur.execute("UPDATE reminders SET sent = 1 WHERE id = ?", (reminder_id,))

    conn.commit()
    conn.close()


async def handle_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "Schedule":
        await schedule(update, context)
    elif text == "Resources":
        await resources(update, context)
    elif text == "About":
        await about(update, context)
    elif text == "Help":
        await help_command(update, context)
    elif text == "My Tasks":
        await list_tasks(update, context)
    elif text == "My Reminders":
        await list_reminders(update, context)
    elif text == "Add Task":
        await update.message.reply_text(
            "Yangi topshiriq qo‘shish uchun shunday yozing:\n"
            "/addtask Ingliz tili uyga vazifa"
        )
    elif text == "Add Reminder":
        await update.message.reply_text(
            "Eslatma qo‘shish uchun shunday yozing:\n"
            "/remind 2026-03-15 18:30 | Kitob o‘qish"
        )


def main():
    init_db()

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("about", about))
    app.add_handler(CommandHandler("schedule", schedule))
    app.add_handler(CommandHandler("resources", resources))
    app.add_handler(CommandHandler("addtask", add_task))
    app.add_handler(CommandHandler("tasks", list_tasks))
    app.add_handler(CommandHandler("done", done_task))
    app.add_handler(CommandHandler("remind", add_reminder))
    app.add_handler(CommandHandler("myreminders", list_reminders))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_buttons))

    if app.job_queue:
        app.job_queue.run_repeating(check_reminders, interval=30, first=10)

    print("Bot ishga tushdi...")
    app.run_polling()

if __name__ == "__main__":
    main()