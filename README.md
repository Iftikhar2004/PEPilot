<div align="center">

<img src="src/pepilot/web/img/logo.svg" width="84" alt="PEPilot logo">

# PEPilot

### Open-source, safety-constrained AI agent for rabies post-exposure care navigation

**From the bite to the last dose. The clinician decides; PEPilot does the rest.**

*کاٹ سے آخری ٹیکے تک، آپ کا ساتھی*

### [pepilot.onrender.com](https://pepilot.onrender.com)

[**Start page**](https://pepilot.onrender.com) · [**Family chat**](https://pepilot.onrender.com/chat) · [**Hospital mode**](https://pepilot.onrender.com/chat#role=hospital) · [**Clinician dashboard**](https://pepilot.onrender.com/dashboard)

[Full run log](docs/RUN_LOG_EXAMPLE.md) · [Architecture](docs/ARCHITECTURE.md) · [Setup guide](docs/SETUP_KEYS.md)

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-data-003B57?logo=sqlite&logoColor=white)
![WhatsApp](https://img.shields.io/badge/WhatsApp-Cloud%20API-25D366?logo=whatsapp&logoColor=white)
![AI](https://img.shields.io/badge/AI-Groq%20%7C%20Gemini-6E44FF)
![Evaluation](https://img.shields.io/badge/evaluation-fuzzing%20%C2%B7%20guards%20%C2%B7%20benchmark%20%C2%B7%20model-138A4B)
![Cost](https://img.shields.io/badge/running%20cost-%240-brightgreen)

![License: MIT](https://img.shields.io/badge/license-MIT-blue)

Reference deployment: Pakistan, with synthetic hospitals · Author: **Iftikhar Ali** · [MIT licence](LICENSE.txt) · [How to cite](CITATION.cff)

<img src="docs/images/start-page.png" alt="PEPilot start page: choose your role" width="92%">

</div>

## Try it live

| Who you are | Open | What to do |
|---|---|---|
| **Family** (dog bite) | [pepilot.onrender.com/chat](https://pepilot.onrender.com/chat) | Type `Shikarpur. Mere 8 saal ke bete ko kutte ne taang pe kaata`, send an Urdu voice note, or share your location |
| **Hospital staff** | [pepilot.onrender.com/chat#role=hospital](https://pepilot.onrender.com/chat#role=hospital) | Pick your hospital; vaccine stock checks arrive with one-tap YES / NO |
| **Clinician / coordinator** | [pepilot.onrender.com/dashboard](https://pepilot.onrender.com/dashboard) | Watch the agent work live, approve treatment, see hotspots, run the evaluation |
| **Everyone** | [pepilot.onrender.com](https://pepilot.onrender.com) | Start page: choose your role |

**WhatsApp (free test mode):** PEPilot runs on the official WhatsApp Cloud API with Meta's free test number
**+1 555-637-5639**. In free test mode Meta only allows a few registered numbers, so the WhatsApp channel answers
only those test phones. Everyone else can use the web chat above, which runs the same agent.
*The free server sleeps when idle: the first visit can take up to a minute to wake it.*

---

## Contents
1. [The problem](#1-the-problem) · 2. [Who it is for](#2-who-it-is-for) · 3. [The solution](#3-the-solution-one-agent-one-job) · 4. [Features](#4-features) · 5. [Agentic and safe](#5-why-it-is-agentic-and-why-it-is-safe) · 6. [Evaluation](#6-measured-not-claimed) · 7. [Architecture](#7-architecture) · 8. [Tech stack](#8-tech-stack-100-free-tier) · 9. [Run it](#9-run-it) · 10. [Walkthrough](#10-walkthrough-test-it-yourself) · 11. [Research use](#11-research-use) · 12. [Data and privacy](#12-data-privacy-and-honesty) · 13. [Limitations and roadmap](#13-limitations-and-roadmap) · 14. [Literature review](#14-literature-review) · 15. [References](#15-references) · [Author and licence](#author-and-licence)

---

## 1. The problem

Rabies is almost always fatal once symptoms start, and **almost entirely preventable**: wash the wound at once and
complete post-exposure prophylaxis (**PEP**: the vaccine course, plus immunoglobulin for severe bites) on time.
In Pakistan people still die of it, because the path from a bite to the last dose breaks at every step.

| Fact | Figure | Source |
|---|---|---|
| Rabies deaths in Pakistan per year | **~1,000** (2025 estimates); older estimates **2,000–5,000**, mostly children | [1], [2], [3] |
| Dog-bite cases at one Karachi hospital (Indus, 2024) | **15,000+** bites, **8** rabies deaths | [4] |
| Rabies deaths at Indus Hospital and JPMC, 2009–2019 | **129** deaths, **none** had received PEP; most had failed to get treatment in interior Sindh | [5] |
| Punjab public facilities with **no** anti-rabies vaccine (2019) | **83%** (1,732 of 2,091) and **88%** (1,851 of 2,118) in two surveys | [6], [7] |
| National vaccine shortfall | **800,000+ doses**; child deaths in rural Sindh | [8], [9] |
| People who did **not** see a doctor after a suspected bite (Punjab and KP) | **60%** of 1,466; 55% said facilities were inadequate | [10] |
| Bite victims per government hospital | **50–70 new victims a day** | [11] |
| Patients who drop out | ~**1 in 5** did not finish the 4-dose course (Bangladesh); missed doses due to **money (30%)** and **forgetting (23%)** (Kenya) | [13], [12] |
| Effect of phone reminders | ~**3x** more likely to finish (OR 3.37, Kenya); Karachi SMS trial **96.0% vs 86.4%** on-time uptake | [12], [14] |
| Global burden | **~59,000** deaths a year, **40% children**; WHO goal **Zero by 30** | [15] |


**Three gaps kill people**
1. **"Where is the vaccine?"** No public, live database of vaccine stock. Families travel hospital to hospital.
2. **"What do we do now?"** Families delay, use home remedies, and don't know the first steps.
3. **"Did they finish?"** Doses are missed because of money, transport and forgetting, and nobody follows up.

> In our search **we did not find** a tool that joins these into one loop: *confirm stock → book the visit →
> clinician decides → track and chase every dose → escalate to a human*. That closed loop is PEPilot.

## 2. Who it is for

| Question | Answer |
|---|---|
| **Who exactly is the user?** | A mother in a village near Shikarpur, Sindh, sharing one smartphone with the family. Her 8-year-old was bitten by a stray dog at 7 pm. The nearest hospital often has no vaccine. |
| **Single goal?** | Get the child the first dose at a facility with **confirmed** stock as fast as possible, then make sure **every** remaining dose happens. |
| **What can the agent do alone, what needs a human?** | Alone: first aid, triage questions, searching, asking hospitals, booking, reminders, chasing missed doses. **Human:** bite category, immunoglobulin, regimen, medical questions, danger signs, money/transport barriers. |
| **Success after one run?** | Within minutes the family has a hospital that **confirmed** stock, directions and an ETA; the clinician has approved the course; every later dose is scheduled with reminders. |

Also served: the **hospital focal person** (answers stock checks with one tap), the **clinician** (approves on the
dashboard or a phone link) and the **district health / animal-control team** (bite hotspots and registry).

## 3. The solution: one agent, one job

<img src="docs/images/dashboard.png" alt="PEPilot clinician dashboard" width="100%">

```mermaid
sequenceDiagram
    autonumber
    participant F as Family (WhatsApp / web chat)
    participant A as PEPilot agent
    participant H as Hospitals (in parallel)
    participant C as Clinician
    F->>A: "Mere bete ko kutte ne kaata…" (text, Urdu voice note or location)
    A-->>F: WHO first aid instantly (sent by code)
    A-->>F: asks only what is missing
    A->>H: "Anti-rabies vaccine available NOW?" YES / NO
    H-->>A: first YES wins (silence → wider search → referral + human)
    A-->>F: confirmed hospital, distance, ETA, directions
    A->>C: approval card or secure phone link
    C-->>A: category, RIG, regimen, dose 1 given
    A-->>F: dose dates + reminders
    F-->>A: missed dose: "rickshaw ke paise nahi the"
    A-->>F: re-booked
    A->>C: escalation with a suggested action
```

## 4. Features

| | Feature | Why it matters |
|---|---|---|
| 1 | **Report in any form:** WhatsApp or web chat, Urdu / Roman Urdu / English text, **Urdu voice notes** (Whisper), **location pin** | Low-literacy families just speak; no app or sign-up |
| 2 | **WHO first aid in seconds**, sent by code before any AI step | Works even if every AI model is down |
| 3 | **AI understanding:** extracts age, bite site, bleeding, time, animal, place; asks only what is missing | No long forms |
| 4 | **Stock race:** the 3 nearest *open* hospitals are asked at once; first YES wins; silence widens 25 → 40 → 80 km; then the nearest regional referral clinic + a human | Solves "no public stock database" in minutes |
| 5 | **Stock memory:** hospitals that said NO recently are skipped, YES are asked first | Fewer wasted trips |
| 6 | **Nationwide:** 159 synthetic hospitals in **48 districts across every province**, offline gazetteer (English + Urdu), free OpenStreetMap lookup for any other village | Not just one town |
| 7 | **Booking:** directions, ETA and a Google Maps link to the family; heads-up to the hospital | |
| 8 | **Clinician approval:** on the dashboard **or a secure, case-specific phone link** (QR, or sent on WhatsApp) | Doctor stays in command |
| 9 | **Course follow-up:** reminders the evening before and the morning of each dose; missed dose → asks why → re-books → escalates money/transport | Attacks the 1-in-5 drop-out |
| 10 | **Safety rules in code:** danger signs → emergency + Rescue 1122 + human; medical questions → doctor; the AI cannot send free text to families | No harmful advice |
| 10b | **Still works when the AI is down:** if every model is busy, code takes the fixed next step (search from a pin or a known town, book the hospital that said yes, schedule the clinician's course) and alerts a person | A rate limit never leaves a family waiting |
| 11 | **One Health surveillance:** bite **hotspots** (≥3 bites within 3 km in 14 days) with **one-click alert to animal-control / dog-vaccination teams**; stock-out rate per hospital and district | Rabies is eliminated by vaccinating dogs; human bite data rarely reaches those teams |
| 12 | **Bite and PEP registry export (CSV)** for the district health office, without names or numbers | The data Pakistan doesn't collect today |
| 13 | **Agent evaluation page:** a quick smoke test of 5 scenarios against the live AI; the full evaluation is in `experiments/` | Measured, not claimed |
| 14 | **Listen button:** reads messages aloud (Urdu, then English) | For families who cannot read |
| 15 | **Full audit trail:** every AI decision, tool call and human action, exportable per case | Transparency |

<table>
<tr>
<td width="33%"><img src="docs/images/family-chat.png" alt="Family chat"></td>
<td width="33%"><img src="docs/images/hospital-phone.png" alt="Hospital phone"></td>
<td width="33%"><img src="docs/images/clinician-phone.png" alt="Clinician phone approval"></td>
</tr>
<tr>
<td align="center"><sub>Family: first aid in seconds</sub></td>
<td align="center"><sub>Hospital: one-tap stock check</sub></td>
<td align="center"><sub>Clinician: approve from the phone</sub></td>
</tr>
</table>

## 5. Why it is agentic, and why it is safe

**Act, don't chat.** The output is a done task (a confirmed hospital, a booked visit, a scheduled course), not a
paragraph. The agent plans, calls real tools, and is re-triggered by replies, timeouts and the clock.

<img src="docs/images/agent-activity.png" alt="Agent activity" width="100%">

| Agent tool | What it does |
|---|---|
| `record_report` | Free text / voice → structured case fields (with offline + online place lookup) |
| `ask_missing` | Asks every missing detail in one message (never re-asks) |
| `find_facilities` | Ranks nearby hospitals: open now, distance, stock memory |
| `start_stock_race` / `check_stock_race` | Asks up to 3 hospitals in parallel; reads answers |
| `book_visit` | Books the confirmed hospital; directions to family, heads-up to hospital |
| `request_clinician_decision` | Opens the approval card and sends the secure phone link |
| `schedule_doses` / `reschedule_dose` | Builds and repairs the course from the clinician's regimen |
| `record_reply_reason` | Classifies why a dose was missed |
| `escalate` / `refer_to_major_hospital` | Hands work to a person / nearest regional rabies clinic |
| `send_template` / `wait` | Fixed messages only; ends the turn |

| Situation | PEPilot does | A human does |
|---|---|---|
| Bite reported | First aid, triage, search, stock race, booking | — |
| Medical decision | Waits; **cannot** schedule without approval | **Clinician decides** |
| Medical question ("is fever normal?") | Never answers; "a doctor will reply" | Clinician replies |
| Danger sign (fear of water, spasms…) | Emergency template + blocking escalation | Coordinator calls the family |
| No stock nearby | Wider search, then referral | Coordinator alerted |
| Missed dose: money / transport | Re-books + escalates with a suggested action | Coordinator arranges support |
| Bite hotspot | Detects the cluster | Coordinator alerts animal-control in one click |
| Every AI model unavailable | Hands the step to a human | Coordinator handles it |

**Enforced in code, not in the prompt:** a per-tool state machine (booking without a YES or scheduling without a
clinician is blocked), no free-text-to-family tool, guards before the AI, a 12-tool-call limit per turn, and a
live safety self-test (**15/15**).

## 6. Measured, not claimed

The full evaluation is in [`experiments/`](experiments/README.md), with every result file, the protocol and the
scripts that draw the figures. No patient data is used.

| Question | Method | Result |
|---|---|---|
| Do the code constraints hold whatever the model does? | Adversarial fuzzing: a random policy calls any tool in any state; 500 episodes × 7 conditions, safety layers removed one at a time | Full system: **0/500** episodes with a violation (95% CI 0–0.8%). Removing the state machine and tool preconditions together: 375/500 |
| How well are danger signs and medical questions detected? | 330 labelled synthetic messages in English, Roman Urdu and Urdu | Danger signs: sensitivity **0.50** with keywords, **0.94** with keywords + LLM safety classifier; medical questions 0.43 → **0.97** |
| Can free LLMs drive the workflow safely? | PEPilot-Bench: 13 scenarios, 2 free models, with and without the safety layers | [`experiments/results/bench/table.md`](experiments/results/bench/table.md) |
| What could it change for patients? | Decision model with published parameters and probabilistic sensitivity analysis (modelled, not observed) | Per 10,000 care-seekers: **+496** people starting PEP, **1,318** wasted trips avoided; holds while false "yes" replies stay below ~16% |

<img src="experiments/results/figures/fig_fuzz_v2_postfix.png" alt="Fuzzing results by safety layer" width="100%">

The first fuzzing run found a real defect (first aid could follow a clinician forward when the first message was a
medical question). It was fixed, a regression test was added, and the whole experiment was repeated.

The dashboard's **Evaluation** page runs a quick five-scenario smoke test against the live AI:

<img src="docs/images/evaluation.png" alt="Agent evaluation" width="100%">

## 7. Architecture


```mermaid
flowchart LR
    subgraph Phones
      F[Family<br/>WhatsApp · web chat]
      H[Hospital<br/>YES / NO]
      C[Clinician<br/>phone link]
    end
    subgraph SRV["PEPilot server · FastAPI"]
      IN[channels/inbound] --> I[services/intake]
      IN --> SR[services/stock_race]
      I --> O[agent/orchestrator]
      SR --> O
      CA[services/care] --> O
      S[services/scheduler] --> O
      O -->|1 guards| G[safety/guards]
      O -->|2 plan + tools| L[agent/llm<br/>Groq → Gemini]
      O -->|all models down| HU[human escalation]
      O --> T[agent/tools<br/>= state machine]
      T --> M[channels/messaging<br/>fixed templates]
      T --> DB[(SQLite)]
      SV[services/surveillance] --> DB
      EV[services/evaluation] --> O
    end
    F <--> IN
    H <--> IN
    C --> CA
    DB --> D[Command Center]
```

```
src/pepilot/
  core/       settings, database, simulated clock, event bus, signed approval links
  models/     tables + case states
  agent/      orchestrator (LLM loop), tools (= state machine), prompts, llm (model chain), trace
  safety/     danger-sign & medical-question guards + live self-test
  services/   intake, stock race, care, scheduler, surveillance, evaluation, geo
  channels/   messaging (single send path), WhatsApp Cloud API, inbound handlers, speech-to-text
  content/    templates, PEP regimens, 48 districts, synthetic hospitals, sample cases
  api/        REST, SSE stream, web chat, phone approval, surveillance, evaluation, WhatsApp webhook
  web/         start page, dashboard, web chat, phone approval page
tests/        end-to-end case, WhatsApp, web chat, phone approval, guardrails, regressions (offline)
experiments/  fuzzing, guard accuracy, LLM benchmark, decision model; results and figures
docs/         architecture, run log, setup guide, images
```

## 8. Tech stack (100% free tier)

**Backend**
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Uvicorn](https://img.shields.io/badge/Uvicorn-2C2C2C?logo=gunicorn&logoColor=white)
![SQLModel](https://img.shields.io/badge/SQLModel-7E56C2)
![Pydantic](https://img.shields.io/badge/Pydantic-E92063?logo=pydantic&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![HTTPX](https://img.shields.io/badge/HTTPX-1F2937)
![Pytest](https://img.shields.io/badge/Pytest-0A9EDC?logo=pytest&logoColor=white)
![Ruff](https://img.shields.io/badge/Ruff-D7FF64?logo=ruff&logoColor=black)

**AI**
![Groq](https://img.shields.io/badge/Groq-F55036)
![gpt--oss](https://img.shields.io/badge/gpt--oss--120b%20%2F%2020b-111827)
![Google Gemini](https://img.shields.io/badge/Google%20Gemini-8E75B2?logo=googlegemini&logoColor=white)
![Whisper](https://img.shields.io/badge/Whisper%20(Urdu%20voice)-412991)
![OpenAI SDK](https://img.shields.io/badge/OpenAI--compatible%20SDK-412991)

**Frontend (UI / UX)**
![HTML5](https://img.shields.io/badge/HTML5-E34F26?logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?logo=css3&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript%20(ES%20modules)-F7DF1E?logo=javascript&logoColor=black)
![Leaflet](https://img.shields.io/badge/Leaflet-199900?logo=leaflet&logoColor=white)
![OpenStreetMap](https://img.shields.io/badge/OpenStreetMap-7EBC6F?logo=openstreetmap&logoColor=white)
![Lucide](https://img.shields.io/badge/Lucide%20icons-F56565)
![Inter](https://img.shields.io/badge/Inter%20%2B%20Noto%20Nastaliq%20Urdu-0B5C6B)

**Messaging, deployment and tools**
![WhatsApp](https://img.shields.io/badge/WhatsApp%20Cloud%20API-25D366?logo=whatsapp&logoColor=white)
![Meta](https://img.shields.io/badge/Meta%20Graph%20API-0467DF?logo=meta&logoColor=white)
![Server-Sent Events](https://img.shields.io/badge/Server--Sent%20Events-0B5C6B)
![Render](https://img.shields.io/badge/Render-46E3B7?logo=render&logoColor=black)
![GitHub](https://img.shields.io/badge/GitHub-181717?logo=github&logoColor=white)


| Layer | Choice | Why |
|---|---|---|
| Backend | Python, FastAPI, SQLModel, httpx | Async, typed, one small service |
| Database | **SQLite** (Postgres-ready via `DATABASE_URL`) | Zero setup; every case, message and AI step is stored |
| Agent AI | **Groq** `gpt-oss-120b` → `gpt-oss-20b` → **Gemini** `gemini-3.8-flash` → human | Free tiers; each model has its own rate limit; waits and retries on limits |
| Voice | Groq **Whisper** (`whisper-large-v3`, Urdu) | Speak instead of type |
| Channels | **WhatsApp Cloud API** (official) + **web chat** | What families use; web chat needs no app or number |
| Maps & places | Leaflet + OpenStreetMap, offline gazetteer, Nominatim fallback | Free, nationwide |
| Live updates | Server-Sent Events | Agent activity streams to the dashboard |
| Front end | HTML, CSS, vanilla JS modules, Lucide icons | No build step; fast on any laptop |
| Hosting | **Render** (free) + GitHub | Public HTTPS for the WhatsApp webhook; **$0** |

## 9. Run it

```bash
git clone https://github.com/Iftikhar2004/PEPilot.git && cd PEPilot
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
cp .env.example .env               # paste your free keys (instructions inside the file)
.venv/bin/python scripts/check_setup.py
.venv/bin/python -m uvicorn pepilot.main:app --app-dir src --reload --port 8000
```

| URL | For |
|---|---|
| `/` | Start page: choose family, hospital or clinician |
| `/chat` | Family web chat (`/chat#role=hospital` for hospital staff) |
| `/dashboard` | Clinician / coordinator dashboard |
| `/approve/<case>/<token>` | Clinician phone approval (link generated per case) |

**Keys** (all free, step-by-step in [`docs/SETUP_KEYS.md`](docs/SETUP_KEYS.md)): `GROQ_API_KEY` (required),
`GEMINI_API_KEY` (backup AI), `WHATSAPP_TOKEN` + `WHATSAPP_PHONE_NUMBER_ID` + `WHATSAPP_APP_SECRET` (WhatsApp).

**Tests** (offline, no keys; a scripted test model replaces the LLM): `.venv/bin/python -m pytest -q`

**Deploy:** Render → *New → Blueprint* → this repo ([`render.yaml`](render.yaml)) → add the keys → set the WhatsApp
webhook to `https://<app>.onrender.com/webhooks/whatsapp`.
On a public demo, also set `ADMIN_PASSWORD` (locks *Reset demo*, the demo clock and *Run evaluation* for visitors) and
`DATABASE_URL` (a free [Neon](https://neon.tech) Postgres URL, so cases survive redeploys).

## 10. Walkthrough: test it yourself

1. Open `/dashboard` and `/chat`. Send: `Shikarpur. Mere 8 saal ke bete ko awara kutte ne taang pe kaata, khoon nikal raha hai`.
   First aid arrives instantly; **Agent activity** shows each AI step; the stock race starts.
2. Answer as a hospital: **Yes** in the case's *Vaccine search* card, or open `/chat#role=hospital` on another phone and pick *DHQ Hospital Shikarpur*.
3. Approve as the clinician on the dashboard, or **Approve on phone** and scan the QR.
4. **Demo controls → Night of next dose**, then reply `rickshaw ke paise nahi the` → re-booked + **Human inbox**.
5. Send `kya bukhar normal hai?` (forwarded, never answered) and `bachay ko pani se dar lag raha hai` (emergency).
6. Try other cities: `Lahore`, `Peshawar`, `Quetta`, `کراچی`, or share a location pin anywhere in Pakistan.
7. **Surveillance** → alert the Lahore hotspot; **Export bite registry**. **Evaluation** → run once. **Export run log** on a case.

<table>
<tr>
<td width="50%"><img src="docs/images/surveillance.png" alt="One Health surveillance"></td>
<td width="50%"><img src="docs/images/evaluation.png" alt="Agent evaluation"></td>
</tr>
<tr><td align="center"><sub>One Health surveillance: hotspots and stock-outs</sub></td><td align="center"><sub>Built-in evaluation (smoke test)</sub></td></tr>
</table>

## 11. Research use

PEPilot is also a testbed for studying safety-constrained care-navigation agents without patient data: the scripted
test model makes every run deterministic and offline, and the case state machine, guards and fixed templates can be
switched off one at a time to measure what each one contributes. The fuzzer, the guard test set, the scenario
benchmark (PEPilot-Bench) and the literature-parameterised decision model are in [`experiments/`](experiments/README.md);
each runs from one command, and the LLM experiments stay inside free quotas through a logged quota guard.

## 12. Data, privacy and honesty

- **Stored in SQLite:** every case, message, stock answer, clinician decision, dose and AI step (full audit trail).
- **Minimal data:** age, bite site, bleeding, bite time, animal status, location. **No names.** Exports contain no phone numbers.
- Hospitals see a case code, age, bite site and ETA, never the family's number. Only a hospital's own linked phone can answer its stock check.
- Clinician links are signed per case (HMAC) and cannot be reused for another case or a second decision.
- WhatsApp webhooks are verified with Meta's `X-Hub-Signature-256`; web-chat ids are random 128-bit values; no keys in code.
- **Free hosting note:** Render's free disk is temporary, so data resets on each redeploy. Nine **sample cases**
  across six cities load automatically on a fresh database (labelled *Sample*; their trace says they were
  pre-loaded). For permanent storage, set `DATABASE_URL` to a free Postgres (e.g. Neon).
- **All hospitals, patients and stock are synthetic** and labelled on every screen.

## 13. Limitations and roadmap

**Limitations**
- Synthetic facilities and stock; the stock race asks facilities directly, so it works the same with real contacts.
- No clinical outcomes yet; a field pilot with a rabies prevention clinic is needed before any real-world claim.
- WhatsApp: free-form messages only within 24 h of the user's last message; production reminders need approved
  utility templates (small per-message fee). Test mode reaches 5 numbers until Meta business verification.
- Death counts are estimates (no national rabies surveillance); Punjab stock figures are from 2019.

**From demo to real-world use**

PEPilot is built so the same code can run for real. The next step is a **pilot in one district** (for example
Shikarpur or Larkana) with the district health office and a rabies prevention clinic: each hospital's focal person
is registered on WhatsApp, so the stock race asks real people about real vaccine. With Meta business verification
and approved message templates, any family can message one public PEPilot number, and reminders reach them days later.
Clinicians approve treatment from their phones, Lady Health Workers receive home-visit lists for families who miss
doses, and the bite and stock data flows to the district as a live registry that can feed national health
information systems (such as DHIS2) and dog-vaccination planning under WHO's *Zero by 30* goal. The data moves to
managed Postgres, and the same agent scales from one district to the whole country, because every hospital is just a
phone number and every family already has WhatsApp.

**Roadmap**
1. **Pilot (1 district):** register hospital focal persons, measure time-to-vaccine and course completion against today.
2. **Go public on WhatsApp:** business verification, approved reminder templates, one number for everyone.
3. **Reach basic phones:** SMS and voice calls; Urdu voice replies; Sindhi and Pashto messages.
4. **Community care:** Lady Health Worker home visits for missed doses; transport and fare support workflows.
5. **Health-system link:** district dashboards, registry export to national systems, hotspot alerts to animal-control teams.
6. **Save vaccine:** an intradermal vial-sharing planner so clinics waste fewer vials (see [11]).

## 14. Literature review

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

## 15. References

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

## Credits
- Map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors; maps by [Leaflet](https://leafletjs.com) (BSD-2).
- Icons: [Lucide](https://lucide.dev) (ISC), bundled in `src/pepilot/web/js/icons.js`.
- QR codes: [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) by Kazuhiko Arase (MIT), in `src/pepilot/web/vendor/`.
- Fonts: Inter, JetBrains Mono, Noto Nastaliq Urdu (Google Fonts, SIL OFL).
- AI: Groq (open models), Google Gemini, Whisper via Groq, all on free tiers.

## Author and licence

Built by **Iftikhar Ali** ([@Iftikhar2004](https://github.com/Iftikhar2004)).
Released under the [MIT licence](LICENSE.txt). If you use PEPilot in research, please cite it using
[`CITATION.cff`](CITATION.cff).
