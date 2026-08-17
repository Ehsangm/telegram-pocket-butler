# 🤖 Pocket Butler Telegram Bot

A small but useful Telegram personal-assistant bot written in Python.

## Features

- 📝 Personal to-do list stored in SQLite
- ⏰ Persistent reminders (restored after restart)
- 🧮 Safe arithmetic calculator — no `eval()`
- ✨ Random motivational quotes
- 🆔 Telegram user/chat ID lookup
- 🎛️ Inline-button menu
- 🔐 Token loaded from environment variables

## Commands

| Command | What it does |
|---|---|
| `/start` | Open the main menu |
| `/todo Buy coffee` | Add a task |
| `/todos` | List open tasks |
| `/done 3` | Complete task #3 |
| `/remind 30 Call Alex` | Remind you in 30 minutes |
| `/quote` | Get a random quote |
| `/calc (12.5*4)+7` | Calculate arithmetic safely |
| `/id` | Show Telegram user/chat IDs |
| `/help` | Show help |

## Quick start

### 1. Create a Telegram bot

Open Telegram and message **@BotFather**:

1. Send `/newbot`
2. Choose a name and username
3. Copy the token BotFather gives you

Never commit that token to GitHub.

### 2. Install

```bash
git clone https://github.com/Ehsangm/telegram-pocket-butler.git
cd telegram-pocket-butler
python -m venv .venv
```

Activate the virtual environment:

**Windows**

```powershell
.venv\Scripts\activate
```

**macOS/Linux**

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure

Copy `.env.example` to `.env` and replace the sample token:

```env
BOT_TOKEN=YOUR_REAL_BOT_TOKEN
DB_PATH=bot.db
```

### 4. Run

```bash
python bot.py
```

Then open your bot in Telegram and send `/start`.

## Security

- `.env` is ignored by Git.
- The bot token is never hard-coded.
- `/calc` parses arithmetic with Python AST and intentionally avoids `eval()`.
- Tasks and reminders are scoped by Telegram chat ID.

## Project structure

```text
telegram-pocket-butler/
├── bot.py
├── requirements.txt
├── .env.example
├── .gitignore
├── LICENSE
└── README.md
```

## License

MIT
