# No Ads Bot

A Telegram bot that keeps group chats free of spam. I built it in 2021, in high school.

## What it does

When someone posts a message or a caption with a `@username` or a `t.me` link, the bot deletes it and warns the sender:

> *Name* don't give ads😡😡😡!!!

The bot's owner can still post links.

**Setup:** add the bot to a group as an admin with the **Delete messages** permission.

## 2026 cleanup

I wrote this in 2021 with python-telegram-bot v13. In 2026 I updated it so it runs on current Python, and fixed bugs I found on rereading:

- **A stray character made the file a syntax error,** so the bot couldn't start.
- **Operator precedence bug:** `a and b and c or d` let anyone skip the check by starting a message with `rbt`, and deleted the owner's own links. I added parentheses and made the exception owner-only.
- **Replying to a deleted message fails,** so the warning is now sent as a new message.
- **Groups were saved with columns in the wrong order and duplicated,** so I moved them to SQLite with one row per group.
- **Captions are now checked for ads,** and photos posted in groups no longer get a reply.
- **The bot token is read from a `.env` file** instead of being written in the code.

## Run it yourself

Requires Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # add your bot token from @BotFather and your Telegram ID
python bot.py
```

Run the tests with `pip install -r requirements-dev.txt` and then `pytest`.

## Admin panel

As the owner (`ADMIN_ID` in `.env`), I get extra buttons in a private chat with the bot:

- **Statistics:** how many groups use the bot
- **Show groups:** the full list
- **Broadcast:** `rbt <text>` sends a message to everyone. Photos, videos and audio work too, with the captions `rbr`, `rbv` or `rba`. The bot shows a preview first, with **Jo'natish** (send) and **Bekor qilish** (cancel) buttons.

## Author

Bobur Khamzaev · Telegram [@bobur_khamzayev](https://t.me/bobur_khamzayev) · MIT License
