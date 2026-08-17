import ast
import logging
import operator
import os
import random
import sqlite3
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
DB_PATH = os.getenv("DB_PATH", "bot.db")

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

QUOTES = [
    "Small progress is still progress. 🚀",
    "Done is better than perfect. ✅",
    "Focus on the next useful step. 🎯",
    "Consistency beats intensity. 🔁",
    "Build something today your future self will thank you for. 🛠️",
]

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                text TEXT NOT NULL,
                done INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                text TEXT NOT NULL,
                due_at TEXT NOT NULL,
                sent INTEGER NOT NULL DEFAULT 0
            );
            """
        )


def menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("📝 Todos", callback_data="todos"),
                InlineKeyboardButton("✨ Quote", callback_data="quote"),
            ],
            [
                InlineKeyboardButton("🆔 My ID", callback_data="id"),
                InlineKeyboardButton("❓ Help", callback_data="help"),
            ],
        ]
    )


HELP_TEXT = """🤖 <b>Pocket Butler</b>

A tiny personal assistant inside Telegram.

<b>Commands</b>
/start — show the menu
/todo &lt;text&gt; — add a task
/todos — list open tasks
/done &lt;id&gt; — finish a task
/remind &lt;minutes&gt; &lt;text&gt; — create a reminder
/quote — random motivational quote
/calc &lt;expression&gt; — safe calculator
/id — show your Telegram IDs
/help — show this help

<b>Examples</b>
<code>/todo Send the report</code>
<code>/remind 30 Call Alex</code>
<code>/calc (12.5*4)+7</code>
"""


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    await update.message.reply_text(
        f"Hey {user.first_name or 'there'} 👋\nI’m your <b>Pocket Butler</b>. What can I do?",
        parse_mode="HTML",
        reply_markup=menu(),
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HELP_TEXT, parse_mode="HTML")


async def todo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = " ".join(context.args).strip()
    if not text:
        await update.message.reply_text("Usage: /todo <task>")
        return

    with db() as conn:
        cur = conn.execute(
            "INSERT INTO todos(chat_id, text, created_at) VALUES (?, ?, ?)",
            (update.effective_chat.id, text, datetime.now(timezone.utc).isoformat()),
        )
        task_id = cur.lastrowid

    await update.message.reply_text(f"✅ Added #{task_id}: {text}")


async def todos(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    with db() as conn:
        rows = conn.execute(
            "SELECT id, text FROM todos WHERE chat_id=? AND done=0 ORDER BY id DESC LIMIT 20",
            (update.effective_chat.id,),
        ).fetchall()

    if not rows:
        await update.message.reply_text("🎉 No open tasks.")
        return

    lines = ["📝 <b>Your open tasks</b>"]
    lines.extend(f"#{row['id']} — {row['text']}" for row in rows)
    lines.append("\nFinish one with <code>/done ID</code>")
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


async def done(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Usage: /done <id>")
        return

    task_id = int(context.args[0])
    with db() as conn:
        cur = conn.execute(
            "UPDATE todos SET done=1 WHERE id=? AND chat_id=? AND done=0",
            (task_id, update.effective_chat.id),
        )

    if cur.rowcount:
        await update.message.reply_text(f"🏁 Task #{task_id} completed.")
    else:
        await update.message.reply_text("I couldn’t find that open task.")


def eval_math(expression: str) -> float:
    if len(expression) > 100:
        raise ValueError("Expression too long")

    tree = ast.parse(expression, mode="eval")

    def walk(node):
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            left = walk(node.left)
            right = walk(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 10:
                raise ValueError("Exponent too large")
            result = OPS[type(node.op)](left, right)
            if abs(result) > 1e15:
                raise ValueError("Result too large")
            return result
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
            return OPS[type(node.op)](walk(node.operand))
        raise ValueError("Unsupported expression")

    return walk(tree)


async def calc(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    expression = " ".join(context.args).strip()
    if not expression:
        await update.message.reply_text("Usage: /calc <expression>")
        return
    try:
        result = eval_math(expression)
        await update.message.reply_text(f"🧮 {expression} = <b>{result:g}</b>", parse_mode="HTML")
    except Exception:
        await update.message.reply_text("⚠️ I can only calculate normal arithmetic expressions.")


async def quote(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(random.choice(QUOTES))


async def id_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        f"👤 User ID: <code>{update.effective_user.id}</code>\n"
        f"💬 Chat ID: <code>{update.effective_chat.id}</code>",
        parse_mode="HTML",
    )


async def remind(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if len(context.args) < 2:
        await update.message.reply_text("Usage: /remind <minutes> <text>")
        return
    try:
        minutes = int(context.args[0])
    except ValueError:
        await update.message.reply_text("Minutes must be a whole number.")
        return

    if minutes < 1 or minutes > 43200:
        await update.message.reply_text("Choose between 1 minute and 30 days.")
        return

    text = " ".join(context.args[1:]).strip()
    due_at = datetime.now(timezone.utc) + timedelta(minutes=minutes)

    with db() as conn:
        cur = conn.execute(
            "INSERT INTO reminders(chat_id, text, due_at) VALUES (?, ?, ?)",
            (update.effective_chat.id, text, due_at.isoformat()),
        )
        reminder_id = cur.lastrowid

    context.job_queue.run_once(
        send_reminder,
        when=minutes * 60,
        data={"reminder_id": reminder_id, "chat_id": update.effective_chat.id, "text": text},
        name=f"reminder-{reminder_id}",
    )
    await update.message.reply_text(f"⏰ Reminder #{reminder_id} set for {minutes} min from now.")


async def send_reminder(context: ContextTypes.DEFAULT_TYPE) -> None:
    data = context.job.data
    with db() as conn:
        row = conn.execute(
            "SELECT sent FROM reminders WHERE id=?", (data["reminder_id"],)
        ).fetchone()
        if not row or row["sent"]:
            return
        conn.execute("UPDATE reminders SET sent=1 WHERE id=?", (data["reminder_id"],))

    await context.bot.send_message(data["chat_id"], f"⏰ <b>Reminder</b>\n{data['text']}", parse_mode="HTML")


async def restore_reminders(application: Application) -> None:
    now = datetime.now(timezone.utc)
    with db() as conn:
        rows = conn.execute(
            "SELECT id, chat_id, text, due_at FROM reminders WHERE sent=0"
        ).fetchall()

    for row in rows:
        due = datetime.fromisoformat(row["due_at"])
        delay = max((due - now).total_seconds(), 1)
        application.job_queue.run_once(
            send_reminder,
            when=delay,
            data={"reminder_id": row["id"], "chat_id": row["chat_id"], "text": row["text"]},
            name=f"reminder-{row['id']}",
        )


async def button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    if query.data == "quote":
        await query.message.reply_text(random.choice(QUOTES))
    elif query.data == "id":
        await query.message.reply_text(
            f"👤 User ID: <code>{query.from_user.id}</code>\n"
            f"💬 Chat ID: <code>{query.message.chat.id}</code>",
            parse_mode="HTML",
        )
    elif query.data == "help":
        await query.message.reply_text(HELP_TEXT, parse_mode="HTML")
    elif query.data == "todos":
        with db() as conn:
            rows = conn.execute(
                "SELECT id, text FROM todos WHERE chat_id=? AND done=0 ORDER BY id DESC LIMIT 20",
                (query.message.chat.id,),
            ).fetchall()
        if rows:
            text = "📝 <b>Your open tasks</b>\n" + "\n".join(
                f"#{row['id']} — {row['text']}" for row in rows
            )
        else:
            text = "🎉 No open tasks."
        await query.message.reply_text(text, parse_mode="HTML")


async def post_init(application: Application) -> None:
    init_db()
    await restore_reminders(application)
    await application.bot.set_my_commands(
        [
            ("start", "Open Pocket Butler"),
            ("todo", "Add a task"),
            ("todos", "List tasks"),
            ("done", "Complete a task"),
            ("remind", "Set a reminder"),
            ("quote", "Get a quote"),
            ("calc", "Calculate something"),
            ("id", "Show Telegram IDs"),
            ("help", "Show help"),
        ]
    )


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is missing. Copy .env.example to .env and add your token.")

    application = Application.builder().token(BOT_TOKEN).post_init(post_init).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_cmd))
    application.add_handler(CommandHandler("todo", todo))
    application.add_handler(CommandHandler("todos", todos))
    application.add_handler(CommandHandler("done", done))
    application.add_handler(CommandHandler("remind", remind))
    application.add_handler(CommandHandler("quote", quote))
    application.add_handler(CommandHandler("calc", calc))
    application.add_handler(CommandHandler("id", id_cmd))
    application.add_handler(CallbackQueryHandler(button))

    logger.info("Pocket Butler is online")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
