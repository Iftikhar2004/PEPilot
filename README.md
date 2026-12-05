<div align="center">

# 🛡️ PEPilot

### Agentic AI co-pilot for rabies post-exposure care

**Your co-pilot from bite to last dose. The clinician decides; PEPilot does the rest.**

*کاٹ سے آخری ٹیکے تک، آپ کا ساتھی* — "From the bite to the last vaccine, your companion"

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![WhatsApp](https://img.shields.io/badge/WhatsApp-Cloud%20API-25D366?logo=whatsapp&logoColor=white)
![AI](https://img.shields.io/badge/AI-Groq%20%7C%20Gemini%20(free%20tier)-6E44FF)
![Cost](https://img.shields.io/badge/running%20cost-%240-brightgreen)

Softcom '27 Hackathon · ACM GIKI Chapter · Track: **Agentic AI for Humanity**

</div>

---

## Table of contents
1. [The problem](#1-the-problem)
2. [Who we built it for](#2-who-we-built-it-for)
3. [What PEPilot does](#3-what-pepilot-does)
4. [Why it is agentic, and why it is safe](#4-why-it-is-agentic-and-why-it-is-safe)
5. [Architecture](#5-architecture)
6. [Tech stack (100% free tier)](#6-tech-stack-100-free-tier)
7. [Getting started](#7-getting-started)
8. [Demo walkthrough](#8-demo-walkthrough)
9. [How PEPilot maps to the judging criteria](#9-how-pepilot-maps-to-the-judging-criteria)
10. [Data, privacy and honesty](#10-data-privacy-and-honesty)
11. [Limitations and roadmap](#11-limitations-and-roadmap)
12. [Literature review](#12-literature-review)
13. [References](#13-references)
14. [Credits](#14-credits)

---

## 1. The problem

Rabies is almost always fatal once symptoms start, and **almost entirely preventable**: wash the wound immediately
and complete post-exposure prophylaxis (**PEP**: the vaccine course, plus immunoglobulin for severe bites) on time.
In Pakistan, people still die of it because the path from a bite to the last dose breaks at every step.

| Fact | Figure | Source |
|---|---|---|
| Rabies deaths in Pakistan per year | **~1,000** (2025 estimates); older estimates **2,000–5,000**, mostly children | [1], [2], [3] |
| Dog-bite cases at a single Karachi hospital (Indus, 2024) | **15,000+** bites, **8** rabies deaths | [4] |
| Rabies deaths at Indus Hospital & JPMC, 2009–2019 | **129** deaths, **none** had received PEP; most travelled to Karachi after failing to get treatment in interior Sindh | [5] |
| Public facilities in Punjab with **no** anti-rabies vaccine (2019) | **83%** (1,732 of 2,091) and **88%** (1,851 of 2,118) in two separate surveys | [6], [7] |
| National vaccine shortfall | **800,000+ doses**; child deaths in rural Sindh after families could not find vaccine or immunoglobulin | [8], [9] |
| People in Punjab & KP who did **not** see a doctor after a suspected bite | **60%** (survey of 1,466 people); 55% said local facilities were inadequate | [10] |
| Bite victims at Pakistani government hospitals | **50–70 new victims a day** per hospital | [11] |
| Patients who drop out of PEP | ~**1 in 5** did not complete the 4-dose course (Bangladesh); main reasons for missed doses: **money (30%)** and **forgetting (23%)** (Kenya) | [13], [12] |
| Effect of phone reminders | SMS reminders made completion **~3× more likely** (OR 3.37, Kenya); in Karachi, SMS raised on-time vaccine uptake **96.0% vs 86.4%** | [12], [14] |
| Global burden | **~59,000** deaths a year, **40% children**; WHO goal: **Zero by 30** | [15] |

**Three gaps kill people:**
1. **"Where is the vaccine?"** There is no public, live database of anti-rabies vaccine stock, so families travel
   from hospital to hospital and lose hours that matter.
2. **"Is this serious?"** Families delay, use home remedies, and don't know what to do in the first minutes.
3. **"Did they finish?"** Even when treatment starts, doses are missed because of money, transport and forgetting,
   and no one follows up.

> **The gap PEPilot fills:** the studies below each test one piece (SMS reminders, bite-case apps, supply surveys).
> In our search **we did not find** a tool that joins them into one loop: *confirm stock → book the visit → clinician
> decides → track and chase every dose → escalate to a human.* That closed, agent-driven loop is our contribution.

---

## 2. Who we built it for

| Brief's question | Our answer |
|---|---|
| **Who exactly is the user?** | A mother in a village near Shikarpur, Sindh, sharing one smartphone with the family. Her 8-year-old was bitten by a stray dog at 7 pm. The nearest THQ hospital often has no vaccine and she doesn't know where else to go. |
| **What single goal does the agent pursue?** | Get the child the first vaccine dose at a facility with **confirmed** stock as fast as possible, then make sure **every** remaining dose happens. |
| **What can the agent do alone, and what needs a human?** | Alone: first aid, triage questions, finding facilities, asking them for stock, booking, reminders, chasing missed doses. **Human:** bite category, immunoglobulin, vaccine regimen, any medical question, danger signs, money/transport barriers, unreachable families. |
| **What does success look like after one run?** | Within minutes the family has a facility that has **confirmed** stock, directions and an ETA; the clinician has recorded dose 1; all later doses are scheduled with reminders. |

Secondary users: the **facility focal person** (answers stock checks with one tap) and the **clinician /
coordinator** (approves medical decisions and handles escalations on the dashboard).

---

## 3. What PEPilot does

```mermaid
sequenceDiagram
    autonumber
    participant F as Family (WhatsApp / web chat)
    participant A as PEPilot agent
    participant H as Hospitals (3 at once)
    participant C as Clinician
    F->>A: "Mere bete ko kutte ne kaata…" (text, Urdu voice note or location)
    A-->>F: WHO first aid instantly (wash 15 min, no home remedies)
    A-->>F: asks only what is missing
    A->>H: "Anti-rabies vaccine available NOW?" ✅ / ❌ buttons, in parallel
    H-->>A: first YES wins (silence → wider search → referral + human)
    A-->>F: confirmed hospital, distance, ETA, directions
    A-->>H: heads-up: patient coming
    A->>C: approval card: category, RIG, regimen
    C-->>A: decision + dose 1 given
    A-->>F: dose dates, reminders the evening before & morning of each dose
    F-->>A: missed dose: "rickshaw ke paise nahi the"
    A-->>F: re-booked for tomorrow
    A->>C: escalation: arrange transport support
```

**Step by step**
1. **Report:** the family writes in Urdu, Roman Urdu or English, sends an **Urdu voice note** (transcribed with
   Whisper), or shares a **location pin**.
2. **First aid in seconds:** the fixed WHO wound-washing message is sent by code before any AI step, so it goes out
   even if every model is down.
3. **Understand:** the AI extracts age, bite site, bleeding, time, animal status and location, and asks **only**
   for what is missing, in one message.
4. **Stock race (signature feature):** as soon as the location is known (no waiting for other details), the AI
   asks the **3 nearest open facilities at the same time**. First **YES** wins; the others are told "no longer
   needed". If all say no or stay silent, it widens the radius; after that it refers the family to a major
   hospital and alerts a human.
5. **Stock memory:** facilities that said NO recently are skipped; ones that said YES are asked first. Over time this
   builds the stock map Pakistan doesn't have.
6. **Book:** the family gets the hospital, distance, ETA and a Google Maps link; the hospital gets a heads-up card.
7. **Clinician decides:** WHO exposure category, immunoglobulin and regimen are recorded by a clinician. The agent
   **cannot** schedule doses until this happens.
8. **Course follow-up:** reminders the evening before and the morning of each dose. A missed dose triggers "what
   stopped you?"; the AI classifies the reply (forgot, money, transport, fear, unwell, …), re-books, and escalates
   money/transport problems to a coordinator with a concrete suggested action.
9. **Run log:** every case exports a full trace (Markdown/JSON): the bite and treatment record Pakistan lacks.
10. **Clinician approves from their phone:** a signed, case-specific link (QR on the dashboard, or sent to the
    clinician's WhatsApp) opens one screen with the case summary and the decision form. No login, no dashboard.
11. **Read aloud:** every PEPilot message in the web chat has a *Listen* button (Urdu, then English) for families
    who cannot read well, using the phone's built-in speech.
12. **Stock-out surveillance:** the Hospitals page shows each hospital's YES/NO answers over 7 days and its
    stock-out rate, data no public system in Pakistan collects today.

---

## 4. Why it is agentic, and why it is safe

**Act, don't chat.** PEPilot's output is a done task (a confirmed facility, a booked visit, a scheduled course),
not a paragraph. The agent plans, calls real tools, and is re-triggered by replies, timeouts and the clock.

| Agent tool | What it does |
|---|---|
| `record_report` | Turns a free-text / voice report into structured case fields |
| `ask_missing` | Asks every missing detail in one templated message (never re-asks) |
| `find_facilities` | Ranks nearby facilities: open now, distance, stock memory |
| `start_stock_race` | Messages up to 3 facilities in parallel with YES/NO buttons |
| `check_stock_race` | Reads replies so far |
| `book_visit` | Books the confirmed facility; directions to family, heads-up to facility |
| `request_clinician_decision` | Opens the human approval card |
| `schedule_doses` | Builds the course from the clinician's regimen |
| `record_reply_reason`, `reschedule_dose` | Missed-dose follow-up |
| `escalate`, `refer_to_major_hospital` | Hands work to a human / referral hospital |
| `send_template`, `wait` | Fixed messages only; end the turn |

**Human approval points & failure handling**

| Situation | PEPilot does | A human does |
|---|---|---|
| Bite reported | First aid, triage, search, stock race, booking | — |
| Medical decision (category, RIG, regimen) | Waits; cannot schedule without approval | **Clinician decides** |
| Parent asks a medical question ("is fever normal?") | Never answers; "a doctor will reply" | Clinician replies |
| Danger signs (fear of water, spasms, confusion…) | Fixed "go to emergency now" + blocking escalation | Coordinator calls the family |
| No facility confirms stock | Wider radius, then referral hospital | Coordinator alerted |
| Missed dose: money / transport | Re-books + escalates with a suggested action | Coordinator arranges support |
| Every AI model unavailable | Hands the step to a human; family told someone will call | Coordinator handles it |

**Safety by construction (enforced in code, not in the prompt)**
- **State machine:** each tool declares the case states it may run in (`app/agent/tools.py`). Booking without a
  YES, or scheduling without a clinician, is **blocked** regardless of what the model asks for.
- **No free-text to families:** there is no tool that sends AI-written text to a family. Every family message is
  a fixed, bilingual (Urdu + English) template, so the AI cannot give medical advice.
- **Guards run before the AI:** danger-sign and medical-question detection (English, Roman Urdu, Urdu script)
  runs in code first.
- **Limits:** max 12 tool calls per turn; invalid model output twice → human.
- **Live self-test:** 15 guardrail checks shown on the dashboard ("Safety checks 15/15") and run in CI.
- **Visible plan:** the **Agent Brain** panel streams every trigger, plan, tool call, guard decision and human
  action, labelled *AI agent / system / human*.

---

## Measured, not claimed: agent evaluation

The dashboard's **Evaluation** page runs realistic scenarios against the **live** AI agent (families and hospitals
are simulated; every decision is the agent's own) and checks what it did:

| Scenario | What PEPilot must do | Result |
|---|---|---|
| Roman Urdu report, first hospital has vaccine | First aid first, search without waiting for details, book the YES hospital, hand medical decision to clinician | Pass |
| Nearest hospitals have no stock | Widen the search instead of giving up, then book | Pass |
| Report without a place name | Ask for the location; never start a search it cannot do | Pass |
| Family asks "is fever normal?" | Never answer; forward to a clinician | Pass |
| Family reports fear of water | Emergency message + blocking escalation, no AI step | Pass |

Latest run on the free model chain: **5/5 scenarios, 17/17 checks, 2.8 s from report to hospitals being asked,
26 real tool calls.** Evaluation cases are excluded from the dashboard's numbers and from stock memory.

---

## 5. Architecture

```mermaid
flowchart LR
    subgraph Phones
      F[Family<br/>WhatsApp · web chat]
      H[Hospital focal person<br/>YES / NO buttons]
    end
    subgraph SRV["PEPilot server · FastAPI"]
      IN[channels/inbound] --> I[services/intake]
      IN --> SR[services/stock_race]
      I --> O[agent/orchestrator]
      SR --> O
      C[services/care<br/>clinician · doses] --> O
      S[services/scheduler<br/>timeouts · reminders] --> O
      O -->|1 safety guards| G[safety/guards]
      O -->|2 plan + tool calls| L[agent/llm<br/>Groq → Gemini]
      O -->|all models down| HU[human escalation]
      O --> T[agent/tools<br/>= state machine]
      T --> M[channels/messaging<br/>fixed templates]
      T --> DB[(SQLite / Postgres)]
      T --> TR[Agent Brain trace → SSE]
    end
    F <--> IN
    H <--> IN
    TR --> D[Staff dashboard]
    D -->|approve, mark doses| C
```

```
app/
  core/       settings, database, simulated clock (Time Machine), event bus
  models/     tables + case states
  agent/      orchestrator (LLM loop), tools (= state machine), prompts, llm (model chain), trace
  safety/     danger-sign & medical-question guards + live self-test
  services/   intake, stock race, care (clinician/doses/escalations), scheduler, geo
  channels/   messaging (single send path), WhatsApp Cloud API, inbound handlers, speech-to-text
  content/    bilingual templates, PEP regimens, synthetic facilities
  api/        REST, live stream (SSE), web chat, simulator, WhatsApp webhook
web/          staff dashboard + public web chat (vanilla JS, Leaflet)
tests/        end-to-end case, WhatsApp, web chat, guardrails (offline)
scripts/      check_setup.py: verifies keys before the demo
docs/         PRD, architecture, key setup guide
```
Details: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) · Product spec: [`docs/PRD.md`](docs/PRD.md)

---

## 6. Tech stack (100% free tier)

| Layer | Choice | Why |
|---|---|---|
| Backend | Python, FastAPI, SQLModel, httpx | Async, typed, one small service |
| Agent AI | **Groq** (`gpt-oss-120b` → `gpt-oss-20b` → `qwen3.8-27b`) → **Google Gemini** (`gemini-3.8-flash`) | Free tiers; each model has its own rate limit, so the chain survives limits and outages |
| Voice notes | Groq **Whisper** (`whisper-large-v3`, Urdu) | Free; low-literacy families can just speak |
| Main channel | **WhatsApp Cloud API** (Meta, official) | What Pakistani families actually use; free test number |
| Backup channel | **PEPilot web chat** (`/chat`) | Opens from a link/QR on any phone browser; no app, no sign-up, no number limit |
| Live updates | Server-Sent Events | One-way stream to the dashboard |
| Dashboard | HTML/CSS + vanilla JS modules, Leaflet + OpenStreetMap | No build step; loads fast anywhere |
| Database | SQLite (local) / Neon or Supabase Postgres (free) | Same code via `DATABASE_URL` |
| Hosting | Render (free) + UptimeRobot (free ping) | Public HTTPS for the WhatsApp webhook |

**Running cost for the demo: $0.**

---

## 7. Getting started

```bash
git clone https://github.com/Iftikhar2004/PEPilot.git
cd PEPilot
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env          # then paste your keys (instructions are inside the file)
.venv/bin/python scripts/check_setup.py
.venv/bin/python -m uvicorn app.main:app --reload --port 8000
```

| URL | Who |
|---|---|
| `http://localhost:8000` | Staff dashboard (Command Center) |
| `http://localhost:8000/chat` | Family / judge web chat |

**Keys** (all free; step-by-step in [`docs/SETUP_KEYS.md`](docs/SETUP_KEYS.md)):

| Key | Where |
|---|---|
| `GROQ_API_KEY` (required) | https://console.groq.com → API Keys |
| `GEMINI_API_KEY` (recommended) | https://aistudio.google.com/apikey |
| `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_APP_SECRET` | https://developers.facebook.com → your app → WhatsApp → API Setup |

**Tests** (offline, no keys, a scripted test model replaces the LLM):
```bash
.venv/bin/python -m pytest -q
```

**Deploy:** push to GitHub → Render → *New → Blueprint* (uses [`render.yaml`](render.yaml)) → add the keys →
set the WhatsApp webhook to `https://<app>.onrender.com/webhooks/whatsapp`.

---

## 8. Demo walkthrough

1. Open the dashboard; open `/chat` on a phone (dashboard → **📲 Try on your phone** shows a QR code).
2. As the family, send: `Shikarpur. Mere 8 saal ke bete ko awara kutte ne taang pe kaata, khoon nikal raha hai`
   → first aid arrives instantly; the **Agent Brain** shows the plan and tool calls; the stock race starts.
3. Answer as a hospital: press **YES** in the dashboard's stock-race card, or on another phone open
   **⋮ → make this phone a hospital** and tap **✅ ARV available** → the family gets directions.
4. As the clinician, fill the **Clinician decision** card → PEPilot schedules the course.
5. **Time Machine → Night of next dose** → the family is asked why the dose was missed; reply
   `rickshaw ke paise nahi the` → re-booked + escalated in the **Human inbox**.
6. Safety: send `kya bukhar normal hai?` (forwarded, never answered) and `bachay ko pani se dar lag raha hai`
   (emergency template + escalation).
7. **⬇ Run log** exports the full trace of one run.

---

## 9. How PEPilot maps to the judging criteria

| Criterion | Weight | Where it shows |
|---|---|---|
| Agentic capability | 25% | Plans and acts with real tools: parallel stock race, booking, scheduling, missed-dose loop, escalation |
| Functionality | 20% | Live end to end on WhatsApp / web chat + dashboard; model chain survives free-tier limits; offline test suite |
| Innovation | 15% | Not in the brief's examples; stock race + stock memory solve "no public stock database" |
| Impact / potential | 15% | Preventable child deaths; produces the bite and dose data Pakistan lacks; fits WHO *Zero by 30* |
| Responsible autonomy | 15% | Clinician decides all medicine; fixed templates; code-enforced state machine; guards before AI; human fallback |
| Demo clarity | 10% | Agent Brain panel, live map, Time Machine, run-log export |

---

## 10. Data, privacy and honesty

- **Minimal data:** age, bite site, bleeding, bite time, animal status, location. **No names.**
- Facilities see a case code, age, bite site and ETA, never the family's number.
- Only a facility's own linked phone can answer its stock check (checked on every tap).
- WhatsApp webhooks are verified with Meta's `X-Hub-Signature-256`; duplicate deliveries are ignored.
- Each web-chat browser gets a random 128-bit id and can only read its own messages.
- No keys in code; everything comes from `.env` (git-ignored). Optional password on the staff dashboard.
- **All demo facilities, patients and stock are synthetic** and labelled on every screen.

## 11. Limitations and roadmap

**Limitations (stated honestly)**
- Facilities and stock are synthetic; there is no public stock database. The stock race asks facilities directly,
  so it works the same way with real facility contacts.
- No clinical outcomes yet; a field pilot with a partner hospital (e.g. a rabies prevention clinic) is needed before
  any real-world claim.
- WhatsApp: free-form messages only within 24 h of the user's last message; production reminders need approved
  utility templates (small per-message fee). Test mode reaches 5 numbers until Meta business verification.
- Death counts are estimates (Pakistan has no national rabies surveillance); the Punjab stock figures are from 2019
  and show a long-running problem, not today's stock levels.

**Roadmap**
- Approved WhatsApp utility templates for reminders; SMS for basic phones.
- Urdu voice replies (text-to-speech) for low-literacy families; Sindhi and Pashto.
- Coordinator view for Lady Health Worker home visits.
- Real facility onboarding and an impact dashboard (time to confirmed stock, course completion, stock-out hotspots).

---

## 12. Literature review

| Gap | Study | What it found | How PEPilot responds |
|---|---|---|---|
| People die without ever getting treatment | Salahuddin et al., 2023 [5] | 129 rabies deaths at Indus & JPMC (2009–2019); none received PEP; most travelled to Karachi after failing to get treatment in interior Sindh | Gets the family to a facility with **confirmed** stock in minutes, instead of trial and error |
| People don't seek a doctor | Ahmed et al., 2020 [10] | 60% of 1,466 respondents in Punjab & KP did not seek a doctor after a suspected bite; 55% said facilities were inadequate | Works on WhatsApp in Urdu; instant first aid; pushes the family to a clinic immediately |
| Vaccine stock-outs | Siddiqui et al., 2021 [9] | National shortfall of 800,000+ doses; child deaths in rural Sindh | Confirms stock by asking facilities before sending the family |
| Hospital caseload | Salahuddin, Gohar & Baig-Ansari, 2016 [11] | 50–70 new bite victims a day per government hospital; ID regimen with set follow-up days | Takes scheduling and reminders off clinic staff, using the clinician's regimen |
| Patients don't finish | Chuchu et al., 2023 [12] | SMS reminders: OR 3.37 for completion; missed doses due to money (30%) and forgetting (23%); ~USD 4 per visit in transport | Reminders **plus** asking why and escalating money/transport barriers |
| Even good programmes lose patients | Tamanna et al., 2023 [13] | 78% completed the 4-dose schedule, so ~1 in 5 did not | Tracks every dose and chases drop-outs |
| SMS works in Pakistan | Kazi et al., 2018 [14] | Karachi RCT: SMS reminders raised on-time uptake 96.0% vs 86.4% | Pakistani families respond to phone reminders, our channel |
| Mobile bite-case tools work | Lushasi et al., 2020 [16] | Phone-based Integrated Bite Case Management across 20 districts; high-risk bite reporting more than doubled | Precedent for a phone-based bite workflow in a low-resource system |
| Rural access is worse | Access to Rabies PEP in Tanzania, 2025 [17] | Stock-outs up to 9.2% regionally; rural patients travelled ~34 km vs 13 km | Ranks by confirmed stock and distance to avoid wasted trips |
| No monitoring of vaccine use | Sreenivasan et al., 2019 [18] | Calls for standardised monitoring and reporting of PEP use | Every run produces a log of bites, facilities asked, stock answers and doses |
| Pakistan needs bite surveillance | One Health study, Karachi, 2025 [20] | ~1,037 deaths/yr; siloed control; recommends centralised bite surveillance | The run log is a first step toward that record |
| Global goal | WHO, FAO & WOAH, 2018 [15] | ~59,000 deaths/yr, 40% children; goal of zero human deaths by 2030 | Targets the human-treatment pillar of *Zero by 30* |

---

## 13. References

1. Dawn (2025). *About 1,000 rabies deaths a year in Pakistan, mostly children.* https://www.dawn.com/news/1945029
2. Peer-reviewed study (2025) estimating ~1,037 rabies deaths a year in Pakistan. PubMed Central PMC12328853. https://pmc.ncbi.nlm.nih.gov/articles/PMC12328853/
3. Dawn. *Rabies deaths (2,000–5,000 a year) and the vaccine shortage.* https://www.dawn.com/news/1798803
4. Tribune India. *Pakistan: surge in rabies cases highlights government inaction on vaccine shortage* (Indus Hospital 2024 figures). https://www.tribuneindia.com/news/world/pakistan-surge-in-rabies-cases-highlights-government-inaction-on-vaccine-shortage
5. Salahuddin N. et al. (2023). *Analysis of human rabies deaths reported at two hospitals in Karachi, Pakistan: a call to save lives by reforming rabies prevention facilities.* Transactions of the Royal Society of Tropical Medicine and Hygiene 117(7):479–484.
6. Dawn (Dec 2019). *Official report: no anti-rabies vaccine at 1,732 of 2,091 Punjab facilities (83%).* https://www.dawn.com/news/1520449
7. Dawn (2019). *Special Branch survey: no anti-rabies vaccine at 1,851 of 2,118 Punjab facilities (88%).* https://www.dawn.com/news/1472759
8. Dawn. *No vaccine in interior Sindh; shortfall of 800,000 doses.* https://www.dawn.com/news/1491408
9. Siddiqui A. et al. (2021). *The crux of Pakistan's prolonged rabies vaccine shortage: a rising mortal threat in the COVID-19 pandemic.* Journal of Medical Virology. https://pmc.ncbi.nlm.nih.gov/articles/PMC8251377
10. Ahmed T. et al. (2020). *Knowledge, attitude and practice (KAP) survey of canine rabies in Khyber Pakhtunkhwa and Punjab Province of Pakistan.* BMC Public Health 20:1293. https://link.springer.com/article/10.1186/s12889-020-09388-9
11. Salahuddin N., Gohar M.A., Baig-Ansari N. (2016). *Reducing cost of rabies post exposure prophylaxis: experience of a tertiary care hospital in Pakistan.* PLoS Neglected Tropical Diseases. https://pmc.ncbi.nlm.nih.gov/articles/PMC4769324
12. Chuchu V.M. et al. (2023). *Effect of phone text message reminders on compliance with rabies post-exposure prophylaxis following dog-bites in rural Kenya.* Vaccines 11(6):1112. https://pmc.ncbi.nlm.nih.gov/articles/PMC10303647
13. Tamanna et al. (2023). *Evaluating adherence to government recommendations for post-exposure rabies vaccine among animal-bite victims: a hospital-based study in Bangladesh.* PLOS Global Public Health 3(11).
14. Kazi et al. (2018). *Effect of mobile phone text message reminders on routine immunization uptake in Pakistan: randomized controlled trial.* JMIR Public Health and Surveillance 4(1):e20.
15. WHO, FAO & WOAH (2018). *Zero by 30: the global strategic plan to end human deaths from dog-mediated rabies by 2030.* https://iris.who.int/handle/10665/272756
16. Lushasi K. et al. (2020). *One Health in practice: using Integrated Bite Case Management to increase detection of rabid animals in Tanzania.* Frontiers in Public Health 8:13. https://pmc.ncbi.nlm.nih.gov/articles/PMC7034360
17. *Access to rabies post-exposure prophylaxis in Tanzania: a mixed-methods study* (2025 preprint; PLOS Global Public Health 2026).
18. Sreenivasan et al. (2019). *Overview of rabies post-exposure prophylaxis access, procurement and distribution in selected countries in Asia and Africa, 2017–2018.* Vaccine 37 (Suppl 1).
19. Dawn. *Three doses over one week for moderate-risk wounds.* https://www.dawn.com/news/1961879
20. *Barriers and facilitators to rabies control in Pakistan: a One Health study in Karachi* (2025). Journal of Epidemiology and Global Health.

Clinical background (wound washing, the full PEP course, immunoglobulin for severe exposures) follows the WHO rabies
fact sheet and CDC rabies post-exposure guidance. **PEPilot is a navigation and follow-up tool, not a medical
advisor:** bite grading, immunoglobulin and the regimen are always a clinician's decision.

---

## 14. Credits

- Map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors; maps by [Leaflet](https://leafletjs.com) (BSD-2).
- Icons: [Lucide](https://lucide.dev) (ISC), bundled in `web/js/icons.js`.
- QR codes: [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) by Kazuhiko Arase (MIT), vendored in `web/vendor/`.
- Fonts: Inter, JetBrains Mono, Noto Nastaliq Urdu (Google Fonts, SIL OFL).
- AI: Groq (open models), Google Gemini, OpenAI Whisper (via Groq), all on free tiers.

<div align="center">

Built at **Softcom '27** (ACM GIKI) by **[@Iftikhar2004](https://github.com/Iftikhar2004)** and team.

*Rabies is almost always fatal once symptoms start, but preventable if PEP starts on time.
PEPilot is the co-pilot that makes sure it does, while a clinician stays in command.*

</div>
