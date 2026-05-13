# Telegram AI Userbot + Control Bot

Two-process Telegram system:

- `userbot`: Telethon account that answers whitelisted users through AI.
- `controlbot`: aiogram v3 bot for owner-only settings control.

PostgreSQL stores users, settings, whitelist, and dialogue memory. Redis stores cached settings, whitelist cache, and message deduplication keys.

## Run

1. Copy `.env.example` to `.env` and fill the values.
2. Put a valid Telethon `StringSession` into `TELEGRAM_STRING_SESSION`.
3. Start services:

```bash
docker compose up -d --build
```

The container never performs interactive Telegram authorization. If `TELEGRAM_STRING_SESSION` is missing or unauthorized, `userbot` exits and Docker restarts it after the configuration is fixed.

## Deploy on Railway

Railway can run this app 24/7, but the two long-running Python processes should be separate services:

- `userbot`: `python -m app.userbot.main`
- `controlbot`: `python -m app.control_bot.main`

Create one Railway project with four services:

1. Add a PostgreSQL service.
2. Add a Redis service.
3. Add a service from this repo for `userbot`.
4. Add another service from this repo for `controlbot`.

For both app services, use the same repo and Dockerfile. Set the Railway start command per service:

```bash
python -m app.userbot.main
```

```bash
python -m app.control_bot.main
```

Set these variables on both app services:

```bash
OWNER_ID=123456789
CONTROL_BOT_TOKEN=...
TELEGRAM_API_ID=...
TELEGRAM_API_HASH=...
TELEGRAM_STRING_SESSION=...
AI_API_KEY=...
AI_API_BASE=https://api.openai.com/v1
DEFAULT_AI_MODEL=gpt-4o-mini
DEFAULT_AI_TEMPERATURE=0.7
LOG_LEVEL=INFO
```

Set `DATABASE_URL` to the Railway PostgreSQL connection URL and `REDIS_URL` to the Railway Redis connection URL. Do not commit `.env`; add secrets in Railway variables.

For 24/7 operation, keep Railway Serverless/App Sleeping disabled on both app services. Run one replica of `userbot` and one replica of `controlbot`; multiple `userbot` replicas can duplicate replies.

The included `railway.json` tells Railway to build with the Dockerfile and restart failed containers. The Dockerfile default command starts `userbot`, so the `controlbot` service must override the start command.

## Generate Telegram String Session

If Python and dependencies are installed locally:

```bash
python scripts/generate_string_session.py
```

If you use Docker:

```bash
docker compose build userbot
docker compose run --rm --no-deps userbot python scripts/generate_string_session.py
```

Copy the printed `TELEGRAM_STRING_SESSION=...` value into `.env`.

## Services

`docker-compose.yml` runs one process per service:

- `userbot`: `python -m app.userbot.main`
- `controlbot`: `python -m app.control_bot.main`
- `postgres`
- `redis`

Only `controlbot` uses Telegram Bot API polling. It also takes a Redis lock before polling, so a second accidental `controlbot` process with the same stack cannot start polling with the same bot token.

## Control Commands

- `/help` - command list
- `/status [free|busy|dnd]` - owner availability
- `/mode [on|off]` - automatic replies
- `/whitelist add|remove|list [telegram_id]` - access list
- `/ai model <name> | temp <0..2>` - AI model and temperature
- `/delay <min> <max>` - random response delay in seconds
- `/memory [on|off]` - dialogue memory
- `/style [neutral|friendly|cold|chaotic]` - response tone
- `/debug [on|off]` - owner-only system block

Control bot access is filtered by `OWNER_ID`.

## Userbot Pipeline

Incoming private messages pass through:

1. Event guard: self/bot/private/text filters and Redis deduplication.
2. Owner status check through `should_reply`.
3. Whitelist check.
4. `AUTO_MODE` check.
5. User UPSERT.
6. Random delay.
7. Memory load.
8. AI request with model, temperature, and history.
9. Style layer.
10. UI format layer.
11. Debug-only system layer.
12. Telegram send.
13. Memory save.

`free` owner status skips replies. `busy` and `dnd` allow replies when whitelist and auto mode allow them.
