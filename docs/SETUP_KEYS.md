# Setup: get the keys, paste them, run, deploy (all free)

## Where the keys go
Everything goes in **one file**: `pepilot/.env` (full path on the build laptop:
`/home/iftikhar-ali/Desktop/projects/hackthon/pepilot/.env`).

Open it in VS Code (`code .env`) or any text editor. Each key has its own labelled step with instructions right above
the line to fill. **Paste right after the `=`**, same line, no spaces, no quotes:

```
✔  GROQ_API_KEY=gsk_8fJk2...
✘  GROQ_API_KEY = "gsk_8fJk2..."
```
Save the file. `.env` is git-ignored, so it is never pushed to GitHub; never send it to anyone.
Then check everything in one command:
```bash
cd pepilot && .venv/bin/python scripts/check_setup.py
```

| Step | Service | Lines you fill in `.env` | Time | Needed? |
|---|---|---|---|---|
| 1 | Groq | `GROQ_API_KEY` | 2 min | **Required** (AI brain + Urdu voice) |
| 2 | Google Gemini | `GEMINI_API_KEY` | 1 min | Recommended (backup AI) |
| 3 | WhatsApp Cloud API (Meta) | `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_TOKEN`, `WHATSAPP_APP_SECRET` | 15 min | **Required** for WhatsApp |
| 4 | Web chat | nothing | 0 | Built in (backup + testing) |
| 5 | Render | `PUBLIC_BASE_URL`, `DASHBOARD_PASSWORD` | 10 min | Required for submission |

---

## Step 1: Groq key (AI brain + voice notes)
1. Open **https://console.groq.com** and click **Sign in** → **Continue with Google**.
2. In the left menu click **API Keys** → **Create API Key** → type `pepilot` → **Submit**.
3. A key starting with `gsk_` appears. Click the **copy icon**. It is shown **only once**; if you lose it, just create another.
4. In `.env`, find `GROQ_API_KEY=` and paste after the `=` → `GROQ_API_KEY=gsk_...` → save.

## Step 2: Gemini key (backup AI)
1. Open **https://aistudio.google.com/apikey** and sign in with Google.
2. Click **Create API key** → choose any project (or let it create one) → **copy** the key (starts with `AIza`).
3. Paste into `.env`: `GEMINI_API_KEY=AIza...` → save.

PEPilot tries Groq's main model → Groq's backup model → Gemini → and only then hands the step to a human.

## Step 3: WhatsApp Cloud API (main channel)
Meta's official API. **Free test mode:** Meta's test number can message up to **5 phone numbers** you add.

**3a. Create the app**
1. Open **https://developers.facebook.com** → **Log in** with Facebook.
   First time? Click **Get started** and register as a developer (verify your phone/email).
2. Top right **My Apps** → **Create App**.
3. Choose the use case **"Connect with customers through WhatsApp"** (wording may vary slightly) → **Next**.
4. App name `PEPilot`, your email → when asked for a **business portfolio**, create one (any name, e.g. "PEPilot Team").
5. Finish. You land on the app dashboard.

**3b. Copy the Phone number ID and token** (left menu → **WhatsApp → API Setup**)
1. Under **"Send and receive messages"**, the **From** field shows Meta's free test number.
   Right under it is **Phone number ID** (a long number). Copy it → `.env` → `WHATSAPP_PHONE_NUMBER_ID=...`
2. Click **Generate access token** → continue/allow → copy the long token (starts with `EAA`) → `.env` → `WHATSAPP_TOKEN=EAA...`
   ⚠ This temporary token **expires after 24 hours**. Make a permanent one in 3e before the demo.
3. **Add the demo phones** (max 5): in the **To** field → **Manage phone number list** → **Add phone number** → enter it with
   country code (e.g. +92 300 1234567) → WhatsApp sends that phone a code → type it in. Repeat for each phone:
   1 family phone, 2–3 "hospital" phones, 1 coordinator.

**3c. Copy the App secret** (lets PEPilot reject fake messages)
Left menu → **App settings → Basic** → **App secret** → **Show** (re-enter your Facebook password) → copy →
`.env` → `WHATSAPP_APP_SECRET=...`

**3d. Connect the webhook** (do this after Step 5 gives you a public URL)
Left menu → **WhatsApp → Configuration** → **Webhook** → **Edit**:
- **Callback URL:** `https://<your-app>.onrender.com/webhooks/whatsapp`
- **Verify token:** copy the value **from** your `.env` line `WHATSAPP_VERIFY_TOKEN=` (already generated for you) and paste it **into** this box
- Click **Verify and save**. Then under **Webhook fields**, find **messages** → **Subscribe**.

**3e. Token that never expires** (do before the demo)
1. Open **https://business.facebook.com/settings** → **Users → System users** → **Add** → name `pepilot-bot`, role **Admin**.
2. Select it → **Assign assets** → **Apps** → PEPilot → full control; also **WhatsApp accounts** → your account → full control.
3. **Generate new token** → app PEPilot → expiry **Never** → tick `whatsapp_business_messaging` and
   `whatsapp_business_management` → **Generate** → copy → replace the value in `.env` → `WHATSAPP_TOKEN=...`

**3f. Optional:** `COORDINATOR_WHATSAPP=923001234567` (country code, no `+`, no spaces; one of your 5 numbers) gets
escalation alerts on WhatsApp.

**Using WhatsApp in the demo**
- Save Meta's test number in each phone's contacts and **send it a message first** (WhatsApp requires the user to start).
- A hospital phone sends: `facility A` (or B, C…). It now gets stock checks with
  **✅ ARV available / ❌ Not available / ✅ ARV + RIG** buttons. `facility off` turns it back into a normal phone.
- Families type, send an Urdu **voice note**, or share **location** (📎 → Location). `new` starts a fresh case.

**Rules to state honestly to users**
- **24-hour window:** free-form messages work only within 24 h of the user's last message (always true in a live demo).
  In production, reminders days later need a Meta-approved **utility template** (small per-message fee; see Meta's
  pricing page for Pakistan).
- **Test mode = 5 numbers;** going live needs Meta business verification. That is why the web chat exists.
- Only the official API is used. Unofficial WhatsApp Web bots break WhatsApp's terms and get numbers banned.

## Step 4: Web chat (backup channel + testing): nothing to set up
- Open **`<your site>/chat`** on any phone (e.g. `http://localhost:8000/chat` on the laptop).
- On the dashboard, click **📲 Try on your phone** to show a **QR code** anyone can scan.
- Works like WhatsApp: type, 🎤 voice note (Urdu), 📍 location, tap buttons. No app, no sign-up, no number limit.
- Menu **⋮ → "make this phone a hospital"** lets a tester act as a hospital and answer stock checks.
- Location and microphone need **https** on a phone (the Render URL), or `localhost` on the laptop itself.

## Run on the laptop
```bash
cd /home/iftikhar-ali/Desktop/projects/hackthon/pepilot
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt   # first time only
.venv/bin/python scripts/check_setup.py                                   # check keys
.venv/bin/python -m uvicorn pepilot.main:app --app-dir src --reload --port 8000             # start
```
- Start page: **http://localhost:8000** · Dashboard (staff): **http://localhost:8000/dashboard**
- Web chat (family/testers): **http://localhost:8000/chat**
- Tests (offline, no keys needed): `.venv/bin/python -m pytest -q`

**WhatsApp needs a public https address.** For quick laptop testing, use a free Cloudflare tunnel (no account):
```bash
# download once from https://github.com/cloudflare/cloudflared/releases  (cloudflared-linux-amd64)
chmod +x cloudflared-linux-amd64 && ./cloudflared-linux-amd64 tunnel --url http://localhost:8000
```
It prints `https://<random>.trycloudflare.com`; use `https://<random>.trycloudflare.com/webhooks/whatsapp` in step 3d.
That address changes every restart, so for the real demo use Render.

## Step 5: Deploy on Render (free, mandatory for submission)
1. Push the repo to GitHub.
2. **https://render.com** → sign in with GitHub → **New → Blueprint** → pick the repo (it reads `render.yaml`).
   (Or **New → Web Service**: Build `pip install -r requirements.txt`, Start `uvicorn pepilot.main:app --app-dir src --host 0.0.0.0 --port $PORT`.)
3. **Environment** tab: add the same keys as your `.env` (`GROQ_API_KEY`, `GEMINI_API_KEY`, `WHATSAPP_*`), plus
   `PUBLIC_BASE_URL=https://<your-app>.onrender.com` and `DASHBOARD_PASSWORD=<choose one>`.
   Render generates its own `WHATSAPP_VERIFY_TOKEN`; copy **that** value into Meta (step 3d).
4. Put the Callback URL `https://<your-app>.onrender.com/webhooks/whatsapp` into Meta (step 3d).
5. Free instances **sleep after ~15 min idle**: create a free monitor at **https://uptimerobot.com** on
   `https://<your-app>.onrender.com/healthz` every 5 minutes, and open the site yourself before the demo.
6. Render's free disk resets on each deploy (fine for a demo). For a database that persists: free **https://neon.tech**
   Postgres → `DATABASE_URL` (and add `psycopg[binary]` to `requirements.txt`).

## If a key leaks
Revoke it right away (Groq → API Keys → delete; Meta → regenerate the system-user token and **reset** the app secret)
and paste the new values.
