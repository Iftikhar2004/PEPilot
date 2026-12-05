# PEPilot: technical brief

**Softcom '27 · Agentic AI for Humanity · Team OneMan Army (Iftikhar Ali)**
Live: https://pepilot.onrender.com · Code: https://github.com/Iftikhar2004/PEPilot

## 1. User and problem
**User:** a mother in a village near Shikarpur, Sindh, sharing one smartphone, whose 8-year-old was bitten by a stray
dog at 7 pm. The nearest hospital often has no rabies vaccine.
**Problem:** rabies is almost 100% preventable with wound washing and an on-time, completed vaccine course (PEP), yet an
estimated 1,000–5,000 people die of it in Pakistan each year. Families can't find vaccine (83–88% of Punjab public
facilities had none in 2019) and ~1 in 5 do not finish the course. Sources: README §1 and §15.
**Goal of the agent:** get the patient the first dose at a facility with *confirmed* stock as fast as possible, then make
sure every remaining dose happens.

## 2. Agent design
One LLM agent with tool calling on top of a deterministic case state machine. **The AI decides what to do; code decides
what is allowed.** Each trigger (family message, hospital reply, timeout, clinician decision, clock) starts one turn:
1. **Safety guards (code):** WHO first aid is sent instantly; danger signs → emergency message + blocking escalation;
   medical questions → forwarded to a clinician, never answered.
2. **Plan and act (AI):** the model sees the case snapshot and *only the tools allowed in the current state*.
3. **Fallback:** Groq `gpt-oss-120b` → `gpt-oss-20b` → `qwen3.8-27b` → Gemini `gemini-3.8-flash`; if all are busy, the
   step is handed to a person. Max 12 tool calls per turn.

## 3. Tools
| Tool | Action | Allowed when |
|---|---|---|
| `record_report` | Free text / voice → case fields; offline gazetteer + OpenStreetMap lookup | intake |
| `ask_missing` | One templated question for all missing fields | intake |
| `send_template` | Fixed, pre-approved message only (no free text to families) | any |
| `find_facilities` | Ranks open hospitals by distance and stock memory | triaging, searching |
| `start_stock_race` / `check_stock_race` | Asks up to 3 hospitals in parallel (YES / NO buttons) | triaging, searching |
| `book_visit` | Books a hospital that said YES; directions + heads-up | only after a YES |
| `request_clinician_decision` | Approval card + signed phone link | booked |
| `schedule_doses` | Builds the course from the clinician's regimen | only after clinician approval |
| `record_reply_reason` / `reschedule_dose` | Missed-dose follow-up | course active |
| `escalate` / `refer_to_major_hospital` | Hand-off to a person / nearest regional rabies clinic | any / after a wider search |

## 4. Approval points and failure handling
| Situation | Agent | Human |
|---|---|---|
| Bite category, immunoglobulin, regimen | Waits; scheduling is blocked in code | **Clinician decides** (dashboard or phone link) |
| Medical question | Never answers | Clinician replies |
| Danger sign | Emergency template + pause | Coordinator calls the family |
| No stock | Widens 25 → 40 → 80 km; referral blocked while nearer hospitals remain | Coordinator alerted on referral |
| Hospital silent | Timeout (2 min) → next round | — |
| Missed dose (money / transport) | Asks why, re-books, escalates with a suggested action | Coordinator arranges support |
| Bite hotspot (≥3 bites, 3 km, 14 days) | Detects cluster | Coordinator alerts animal-control in one click |
| All AI models busy | Hands the step to a person | Coordinator handles it |
| Message not delivered | Retries once, records the reason | Visible on the dashboard |

## 5. Log of one full run
The complete trace of a live run (case PEP-0010: Roman Urdu report → first aid → AI search → hospital YES → booking →
clinician approval via phone link → course scheduled) is in [`RUN_LOG_EXAMPLE.md`](RUN_LOG_EXAMPLE.md). Every case can
export its own log from the dashboard (**Export run log**).

## 6. Evaluation
Live scenarios against the real agent (Evaluation page): **5/5 scenarios, 17/17 checks, 2.8 s from report to hospitals
being asked.** The safety self-test passes 15/15, and an offline test suite covers the full case, WhatsApp, the web chat
and phone approval.

## 7. Implementation
Python · FastAPI · SQLModel · SQLite · Groq / Gemini (OpenAI-compatible) · Whisper · WhatsApp Cloud API (HMAC-verified
webhook) · web chat · Leaflet + OpenStreetMap · Server-Sent Events · Render. 159 synthetic hospitals in 48 districts.
Running cost: $0. Details: [`ARCHITECTURE.md`](ARCHITECTURE.md), [`PRD.md`](PRD.md), [`SETUP_KEYS.md`](SETUP_KEYS.md).

## 8. Limitations
Synthetic hospitals and stock; no clinical outcomes yet (a field pilot with a rabies clinic is next). WhatsApp
reminders after 24 h need approved templates; test mode reaches 5 numbers. Free hosting resets data on redeploy (sample
cases reload automatically).
