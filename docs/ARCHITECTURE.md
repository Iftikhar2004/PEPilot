# PEPilot architecture

PEPilot is **one agent** (an LLM with tool calling) sitting on top of a **deterministic case state machine**.
The LLM decides *what to do next*; code decides *what is allowed*. Medical decisions belong to a clinician, and
every family-facing message is a fixed, pre-written template.

## System overview

```mermaid
flowchart LR
    subgraph Phones
      F[Family<br/>WhatsApp: text, Urdu voice, location]
      H[Facility focal person<br/>WhatsApp: YES / NO buttons]
    end
    subgraph SRV["PEPilot server · FastAPI"]
      R[channels/whatsapp_router · api/chat<br/>→ channels/inbound] --> I[services/intake]
      R --> SR[services/stock_race]
      I --> O
      SR --> O
      C[services/care<br/>clinician · doses · escalations] --> O
      S[services/scheduler<br/>timeouts · reminders · missed doses] --> O
      O[agent/orchestrator] -->|1 safety guards| G[safety/guards]
      O -->|2 plan + tool calls| L[agent/llm<br/>Groq / Gemini free tier]
      O -->|all AI models down| HU[human coordinator<br/>escalation]
      O --> T[agent/tools<br/>= state machine]
      T --> M[channels/messaging<br/>fixed templates only]
      T --> DB[(SQLite / Postgres)]
      T --> TR[agent/trace → SSE]
    end
    F <--> R
    H <--> R
    M --> F
    M --> H
    TR --> D[web dashboard<br/>Command Center]
    D -->|clinician approves, marks doses| C
```

## One agent turn

```mermaid
sequenceDiagram
    participant E as Trigger (message / reply / timeout / clinician)
    participant O as Orchestrator
    participant G as Safety guards (code)
    participant L as LLM (free tier)
    participant T as Tools (state machine)
    E->>O: trigger + case id (one lock per case)
    O->>G: danger sign? medical question?
    alt danger sign
        G-->>O: fixed emergency template + blocking escalation (LLM skipped)
    else normal
        O->>L: system prompt + case snapshot + ONLY tools allowed in this state
        loop up to 12 tool calls
            L->>T: tool call (+ one-line reason)
            T-->>T: check state, validate args, enforce guards
            T-->>L: result or "BLOCKED: …"
        end
        Note over O,L: model error → backup model → Gemini → hand the step to a human
    end
    O-->>E: every step streamed to the Agent Brain panel
```

## Case state machine

```mermaid
stateDiagram-v2
    [*] --> REPORTED
    REPORTED --> TRIAGING: record_report
    TRIAGING --> SEARCHING: start_stock_race
    SEARCHING --> STOCK_CONFIRMED: facility taps YES
    SEARCHING --> SEARCHING: all NO / timeout → wider radius
    SEARCHING --> REFERRED: no stock after 2 rounds
    STOCK_CONFIRMED --> BOOKED: book_visit
    BOOKED --> AWAITING_CLINICIAN: request_clinician_decision
    AWAITING_CLINICIAN --> COURSE_ACTIVE: clinician approves → schedule_doses
    COURSE_ACTIVE --> COMPLETED: all doses given
    TRIAGING --> ESCALATED: danger sign
    COURSE_ACTIVE --> ESCALATED: danger sign
    ESCALATED --> COURSE_ACTIVE: coordinator resolves
```

Which tool may run in which state is declared next to each tool in `src/pepilot/agent/tools.py`
(`allowed={...}`). Examples:
- `schedule_doses` is allowed **only** in `AWAITING_CLINICIAN` and also refuses unless a clinician decision exists.
- `book_visit` refuses unless that facility replied **YES** for this case.
- `start_stock_race` refuses if a race is already running or 3 rounds were tried.
- There is **no** tool that sends free text to a family; `send_template` accepts a fixed allow-list only.

## Folder structure

| Folder | Responsibility |
|---|---|
| `src/pepilot/core/` | settings from env, DB engine, simulated clock (Time Machine), in-process event bus |
| `src/pepilot/models/` | SQLModel tables and the case states |
| `src/pepilot/agent/` | `orchestrator` (LLM loop), `tools` (state machine), `prompts`, `llm` (Groq → Gemini model chain), `trace` (Agent Brain log) |
| `src/pepilot/safety/` | deterministic danger-sign / medical-question detection (English, Roman Urdu, Urdu) + live self-test |
| `src/pepilot/services/` | business flows: intake, stock race, care (clinician, doses, escalations), scheduler, geo (gazetteer + OSM lookup), surveillance (hotspots, stock-outs), evaluation (live scenarios) |
| `src/pepilot/channels/` | the single `messaging.send` path; `whatsapp` Cloud API client + webhook router; channel-neutral `inbound` handlers shared with the web chat; Whisper speech-to-text |
| `src/pepilot/content/` | bilingual templates, PEP regimens, synthetic facilities |
| `src/pepilot/api/` | REST routes, SSE stream, public web chat (`chat.py`), phone simulator, WhatsApp webhook, auth |
| `src/pepilot/web/` | dashboard (vanilla JS modules + Leaflet), served by the same app |
| `tests/` | offline end-to-end case run + guardrail suite |
| `scripts/` | `check_setup.py` verifies keys before the demo |

## Design decisions

| Decision | Why |
|---|---|
| One agent, not many | fewer moving parts to fail in production; one audit trail per case |
| LLM picks tools, code enforces rules | the LLM handles messy Urdu/Roman Urdu and planning; safety never depends on a prompt |
| Guards run **before** the LLM | danger signs get the emergency template even if the LLM is down or wrong |
| Backup model → second provider → human | free tiers rate-limit; every decision stays AI-made, and when no AI is reachable a person takes over instead of a script |
| First aid, danger signs, medical questions handled in code | these must never depend on a model being online or correct |
| Stock race in parallel, first YES wins | there is no public vaccine-stock database; asking 3 facilities at once is fast |
| Stock memory (24 h) | facilities that said NO recently are skipped; recent YES are asked first |
| Simulated clock | reminders and missed doses happen over days; the Time Machine shows them in a 5-minute video |
| WhatsApp first, web chat as backup | families in Pakistan use WhatsApp; the official Cloud API is free for a 5-number test. The web chat (`/chat`) opens on any phone browser with no install and no number limit, so judges can try it; both feed the same `inbound` handlers. Telegram was dropped (not used in Pakistan); SMS is paid, so it's future work |
| SSE over WebSockets | one-way live updates are all the dashboard needs |
| No build step for the dashboard | loads instantly, deploys with the API, nothing to break in a live deployment |

## Data & privacy
- Only what the workflow needs: age, bite site, bleeding, bite time, animal status, location. **No names.**
- Facilities receive case code + age + bite site + ETA, never the family's phone or chat id.
- Only the facility's own linked phone (same channel + same number/chat) can answer its stock check (checked on every button press).
- WhatsApp webhooks are verified with Meta's `X-Hub-Signature-256` (HMAC of the body with the app secret); duplicate
  deliveries are ignored; the dashboard can be password-protected.
- Each web-chat browser gets a random 128-bit chat id; a chat can only read its own messages (no accounts, no phone numbers).
- No keys in code: everything comes from environment variables.
- Demo data is synthetic and labelled on every screen.

## Added after the first build
- **Signed approval links** (`src/pepilot/core/security.py`, `src/pepilot/api/approve.py`): HMAC per case; the clinician decides on a phone.
- **Surveillance** (`src/pepilot/services/surveillance.py`): greedy clustering of bites (3 km, 14 days, >= 3) into hotspots;
  alerts are stored in `SurveillanceAlert` and sent to the coordinator; CSV registry export without names or numbers.
- **Evaluation** (`src/pepilot/services/evaluation.py`): scenarios drive the real agent with simulated families and hospitals;
  eval cases (`eval-*`) are excluded from dashboard numbers and stock memory.
- **Sample data** (`src/pepilot/content/samples.py`): loaded on an empty database so a fresh free deployment shows every state.
