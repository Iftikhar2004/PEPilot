# Setup: keys, running locally, deploying (all free)

You need **2 keys** for the full experience. Both are free, and neither needs a credit card.

| Key | What it powers | Required? |
|---|---|---|
| `GROQ_API_KEY` | the agent's LLM brain + Urdu voice-note transcription | **Yes** (without any AI key every step goes to a human) |
| `TELEGRAM_BOT_TOKEN` | real phones: family chat, facility YES/NO buttons | Yes for live phones (the dashboard simulator works without it) |
| `GEMINI_API_KEY` | backup AI provider if Groq is rate-limited | Strongly recommended |

All keys go in the **`.env`** file in the project root. `.env` is git-ignored, so it is never pushed to GitHub.
`.env.example` shows every setting with comments.

---

## 1. Groq API key (LLM + voice), about 2 minutes
1. Open **https://console.groq.com** and sign in with Google or GitHub.
2. In the left menu click **API Keys**, then **Create API Key**, and name it `pepilot`.
3. Copy the key (it starts with `gsk_`). It is shown **only once**.
4. Paste it into `.env`:
   ```
   GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxx
   ```
5. Free-tier limits are per model (roughly 30 requests/minute; daily caps vary). See **Settings → Limits** in the console.
   PEPilot automatically switches to `GROQ_BACKUP_MODEL` if the main model hits a limit, then to Gemini, then hands the step to a human.

## 2. Telegram bot token, about 2 minutes
1. In Telegram, search for **@BotFather** (blue verified tick) and press **Start**.
2. Send `/newbot`.
3. Name: `PEPilot Demo`. Username: must end in `bot`, e.g. `pepilot_giki_bot`.
4. BotFather replies with a token like `7123456789:AAH...`. Paste it into `.env`:
   ```
   TELEGRAM_BOT_TOKEN=7123456789:AAH...
   ```
5. Optional polish: `/setdescription`, `/setabouttext`, `/setuserpic` in BotFather.
6. **Coordinator alerts (optional):** message your bot `/whoami`, copy the number it replies with into `COORDINATOR_CHAT_ID`.

> One bot token can serve **one** running copy at a time. If the deployed server uses it (webhook), don't also run it
> locally (polling), because local polling removes the webhook. Easiest: make two bots, `..._dev_bot` for laptops and
> `..._bot` for the deployed demo.

## 3. Gemini key (optional backup LLM)
1. Open **https://aistudio.google.com/apikey** → **Create API key**.
2. Paste into `.env` as `GEMINI_API_KEY=...`.
3. With both keys set, Gemini is used automatically when Groq fails. To make Gemini go first: `LLM_PROVIDER=gemini`.
   Set `GEMINI_MODEL` to a model from the check script's list.

## 4. Check everything
```bash
.venv/bin/python scripts/check_setup.py
```
It lists the models your key can use, makes one real tool call with each configured model, and checks the bot token.
If a model name is wrong or retired, pick one from the printed list and update `GROQ_MODEL` / `GROQ_BACKUP_MODEL` / `GEMINI_MODEL` in `.env`.

## 5. Run locally
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m uvicorn app.main:app --reload
```
Open **http://localhost:8000** to see the Command Center. With `TELEGRAM_MODE=polling` the bot works from your laptop
with no public URL (no ngrok).

**Demo phones:** on each teammate's Telegram, open the bot and send `/facility A` (or B, C…). That phone now *is*
facility A and receives stock checks with YES/NO buttons. `/facility off` unlinks it. Any other chat acts as a family.

Run the tests (offline, no keys needed):
```bash
.venv/bin/python -m pytest -q
```

## 6. Deploy on Render (free, mandatory for submission)
1. Push the repo to GitHub.
2. On **https://render.com**: **New → Blueprint**, pick the repo (it reads `render.yaml`).
   Or **New → Web Service** with:
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
3. Under **Environment**, add the same values as your `.env`, plus:
   ```
   TELEGRAM_MODE=webhook
   PUBLIC_BASE_URL=https://<your-service>.onrender.com
   DASHBOARD_PASSWORD=<something strong>
   ```
   Keep `TELEGRAM_WEBHOOK_SECRET` (any long random string). Telegram sends it back on every call, so nobody else can fake updates.
4. The free instance **sleeps after ~15 minutes idle**. Create a free monitor on **https://uptimerobot.com** that hits
   `https://<your-service>.onrender.com/healthz` every 5 minutes, and open the URL yourself before the demo.
5. SQLite on Render's free disk resets on every deploy. That's fine for a demo. For persistence, create a free Postgres on
   **https://neon.tech** and set `DATABASE_URL` (then add `psycopg[binary]` to `requirements.txt`).

## If a key leaks
Revoke it immediately (Groq console → API Keys → delete; BotFather → `/revoke`) and create a new one.
