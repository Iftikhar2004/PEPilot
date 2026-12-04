# Setup: keys, running locally, deploying (all free)

All keys go in **`.env`** in the project root. It is git-ignored, so it is never pushed to GitHub.
`.env.example` documents every setting. After pasting, run `.venv/bin/python scripts/check_setup.py`.

| # | Service | `.env` keys | What it powers | Needed? |
|---|---|---|---|---|
| 1 | Groq | `GROQ_API_KEY` | the AI agent + Urdu voice notes | **Required** |
| 2 | Google Gemini | `GEMINI_API_KEY` | backup AI provider | Strongly recommended |
| 3 | WhatsApp Cloud API (Meta) | `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_APP_SECRET` (`WHATSAPP_VERIFY_TOKEN` is pre-generated) | **main channel**: family + facility phones | **Required** for WhatsApp |
| 4 | Telegram bot | `TELEGRAM_BOT_TOKEN` | backup channel anyone can try (no 5-number limit) | Recommended |
| 5 | Render | `PUBLIC_BASE_URL`, `DASHBOARD_PASSWORD` | public HTTPS URL (mandatory deployment; WhatsApp webhook) | Required for submission |

---

## 1. Groq API key (AI + voice), about 2 minutes
1. Open **https://console.groq.com** and sign in with Google or GitHub (free, no card).
2. **API Keys** → **Create API Key** → name it `pepilot` → copy (starts with `gsk_`, shown only once).
3. `.env` → `GROQ_API_KEY=gsk_...`

## 2. Gemini API key (backup AI), about 1 minute
1. Open **https://aistudio.google.com/apikey** → **Create API key**.
2. `.env` → `GEMINI_API_KEY=...`
   PEPilot tries Groq's main model, then Groq's backup model, then Gemini, and only then hands the step to a human.

## 3. WhatsApp Cloud API (main channel), about 15 minutes
Official Meta API. **Free for the hackathon:** Meta's test number can message up to **5 phone numbers** you add.

1. Go to **https://developers.facebook.com**, log in with Facebook, and click **Get started** if it's your first time
   (register as a developer and verify your phone).
2. **My Apps → Create app** → choose the **WhatsApp / "Connect with customers through WhatsApp"** use case →
   name it `PEPilot` → create or select a business portfolio when asked.
3. In the app dashboard, open **WhatsApp → API Setup**. Meta has created a **test phone number** for you. Copy:
   - **Phone number ID** → `WHATSAPP_PHONE_NUMBER_ID=`
   - Click **Generate access token** → `WHATSAPP_TOKEN=` (this temporary token **expires after 24 h**; see step 7)
4. **Add the phones that will be used in the demo** (max 5): in API Setup, use the **To** field → **Manage phone number list**
   → add each number (WhatsApp sends it a code). Typical: 1 family phone, 2–3 facility phones, 1 coordinator.
5. **App secret** (lets PEPilot reject fake webhooks): **App settings → Basic → App secret → Show** → `WHATSAPP_APP_SECRET=`
6. **Webhook** (Meta needs a public HTTPS URL; see section 6 for deploying, or section 5 for a laptop tunnel):
   **WhatsApp → Configuration → Webhook → Edit**
   - Callback URL: `https://<your public URL>/webhooks/whatsapp`
   - Verify token: copy the `WHATSAPP_VERIFY_TOKEN` value from your `.env` (already generated)
   - **Verify and save**, then under **Webhook fields** click **Subscribe** next to **messages**.
7. **Token that doesn't expire** (do this before the demo): **https://business.facebook.com/settings** →
   **Users → System users → Add** (role Admin) → **Assign assets**: your app (full control) and your WhatsApp account →
   **Generate new token** → select the app → permissions `whatsapp_business_messaging` and `whatsapp_business_management`
   → expiry **Never** → paste into `WHATSAPP_TOKEN=`.
8. Optional: `COORDINATOR_WHATSAPP=923001234567` (country code, no `+`; must be one of the 5 numbers) receives escalations.

**How the demo phones work on WhatsApp**
- Save the test number in each phone's contacts and send it a message: **the user must message first**.
- A teammate's phone becomes a hospital by sending: `facility A` (or `facility B`, `facility C`…). It then receives stock
  checks with **✅ ARV available / ❌ Not available / ✅ ARV + RIG** buttons. `facility off` unlinks it.
- Any other phone is a family: type, send an Urdu **voice note**, or share **location** (📎 → Location).

**WhatsApp rules to know (and say honestly to judges)**
- **24-hour window:** free-form messages can only be sent within 24 h of that user's last message. In a live demo
  everyone has just messaged, so all messages go through. In production, reminders days later must use a
  Meta-approved **utility template** (small per-message fee; see Meta's pricing page for Pakistan rates).
- **Test mode = 5 numbers.** Going live needs Meta business verification and a real number. That's why Telegram is
  kept as a backup: judges can try PEPilot on their own phones there.
- If a message fails (outside the window, number not allow-listed), the dashboard shows **"⚠ not delivered"** with the reason.
- We use only the official API. Unofficial WhatsApp Web bots break WhatsApp's terms and get numbers banned.

## 4. Telegram bot (backup channel), about 2 minutes
1. In Telegram, message **@BotFather** → `/newbot` → name `PEPilot Demo` → username ending in `bot`.
2. Copy the token → `TELEGRAM_BOT_TOKEN=`
3. Same commands as WhatsApp: `/facility A`, `/facility off`, `/whoami` (gives the id for `COORDINATOR_CHAT_ID`).
> One bot token serves one running copy. If the deployed server uses it (`TELEGRAM_MODE=webhook`), don't also run it
> on a laptop with polling. Easiest: one `..._dev_bot` for laptops and one `..._bot` for the deployed demo.

## 5. Run locally
```bash
cd pepilot
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt   # first time only
.venv/bin/python scripts/check_setup.py                                   # verify keys
.venv/bin/python -m uvicorn app.main:app --reload --port 8000
```
Open **http://localhost:8000** to see the Command Center. Telegram works from the laptop immediately (polling).

**WhatsApp on a laptop needs a public HTTPS URL.** Free option, no account: Cloudflare quick tunnel.
```bash
# download once: https://github.com/cloudflare/cloudflared/releases (cloudflared-linux-amd64)
./cloudflared-linux-amd64 tunnel --url http://localhost:8000
```
It prints `https://<random>.trycloudflare.com`; use `https://<random>.trycloudflare.com/webhooks/whatsapp` as the
Callback URL in Meta. The URL changes every restart, so for the demo use the Render URL instead.

Tests (offline, no keys needed): `.venv/bin/python -m pytest -q`

## 6. Deploy on Render (free, mandatory for submission)
1. Push the repo to GitHub.
2. **https://render.com** → **New → Blueprint** → pick the repo (reads `render.yaml`), or **New → Web Service**:
   - Build: `pip install -r requirements.txt` · Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
3. **Environment**: paste the same keys as `.env`, plus:
   `PUBLIC_BASE_URL=https://<service>.onrender.com`, `TELEGRAM_MODE=webhook`, `DASHBOARD_PASSWORD=<strong>`
   (copy `WHATSAPP_VERIFY_TOKEN` from Render's environment page into Meta's webhook settings).
4. In Meta → WhatsApp → Configuration, set the Callback URL to `https://<service>.onrender.com/webhooks/whatsapp`.
5. The free instance **sleeps after ~15 min idle**. Add a free monitor on **https://uptimerobot.com** that hits
   `https://<service>.onrender.com/healthz` every 5 minutes, and open the URL yourself before the demo.
6. SQLite on Render's free disk resets on each deploy, which is fine for a demo. For persistence use a free
   **https://neon.tech** Postgres URL in `DATABASE_URL` (and add `psycopg[binary]` to `requirements.txt`).

## If a key leaks
Revoke it immediately: Groq console → delete key; Meta → regenerate the system-user token and reset the app secret;
BotFather → `/revoke`. Then paste new values.
