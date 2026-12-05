# PEPilot: pitch video script (Roman Urdu voice-over)

**Length:** about 7 minutes · **Voice:** calm, confident Urdu (Pakistani accent), medium pace
**Visuals:** the 24 images in [`docs/screenshots/`](../screenshots), used in numeric order (01 → 24)
**Team:** OneMan Army · **Built solo by:** Iftikhar Ali · **Event:** Softcom '27 (ACM GIKI), track *Agentic AI for Humanity*

---

## 1. Master prompt (paste this into the AI video tool, then upload the screenshots folder)

```
Create a 7-minute professional pitch video for a hackathon project called "PEPilot".

INPUTS
- Use the uploaded images in exact filename order: 01-title.png … 24-team.png. One scene per image.
- Use the scene-by-scene Roman Urdu voice-over below. Generate the narration as natural URDU speech
  (Pakistani accent, warm and confident, medium pace). Technical words (AI agent, dashboard, WhatsApp,
  hospital, vaccine, PEP, clinician) stay in English as written.
- Show the "On-screen text" line for each scene as a clean lower-third caption in English.

STYLE
- Clean, modern health-tech look: white background, teal (#0B5C6B) and green (#138A4B) accents.
- Gentle Ken Burns zoom and pan on each screenshot toward the area described in "Focus".
- Smooth crossfades (0.4 s). No flashy transitions, no stock people, no emojis.
- Soft, hopeful background music (piano + light strings), ducked under the voice.
- Scenes 02 (problem) slightly slower and more serious; scenes 04–12 (live workflow) energetic.
- End card: PEPilot logo, "Team OneMan Army · Built solo by Iftikhar Ali",
  "pepilot.onrender.com" and "github.com/Iftikhar2004/PEPilot".

RULES
- Do not invent statistics. Only use the numbers in the script.
- Do not show any real patient. All hospitals and patients in the images are synthetic demo data.
```

---

## 2. Scene-by-scene script

> Format: **Image** · Duration · Focus (where the camera zooms) · Voice-over (Roman Urdu) · On-screen text

### Scene 1: Title
**Image:** `01-title.png` · 0:00–0:15 · Focus: the headline, then the Urdu tagline
**Voice-over:**
"Assalam-o-Alaikum. Mera naam Iftikhar Ali hai, aur meri team ka naam hai OneMan Army, kyun ke yeh poora project maine akele banaya hai. Yeh hai PEPilot: kutte ke kaatne se le kar aakhri teekay tak, aap ka saathi."
**On-screen text:** PEPilot · Agentic AI for rabies post-exposure care · Team OneMan Army

### Scene 2: The problem
**Image:** `02-problem-statistics.png` · 0:15–1:05 · Focus: each red number, one by one
**Voice-over:**
"Rabies ek aisi bimari hai jo symptoms shuru hone ke baad taqreeban hamesha jaan le leti hai. Lekin agar zakhm foran dhoya jaye aur vaccine ka course waqt par shuru aur mukammal ho, to yeh sau feesad roki ja sakti hai.
Phir bhi Pakistan mein har saal andazan ek hazaar se paanch hazaar log rabies se mar jaate hain, aur in mein zyada tar bachay hain. Yeh figures Dawn 2025 aur PMC ki 2025 ki research se hain.
Karachi ke Indus Hospital aur JPMC mein 2009 se 2019 tak rabies se 129 mautein hui, aur in mein se kisi ek ko bhi vaccine nahi mili thi. Yeh Salahuddin aur saathiyon ki 2023 ki research hai.
2019 ke surveys ke mutabiq Punjab ke 83 se 88 feesad sarkari hospitals mein anti-rabies vaccine maujood hi nahi thi. Mulk mein aath lakh se zyada doses ki kami thi.
Saath feesad log kaatne ke baad doctor ke paas jaate hi nahi. Aur jo jaate hain, un mein se har paanch mein se ek course poora nahi karta, zyada tar paison ki kami aur bhool jaane ki wajah se.
Duniya bhar mein har saal unsath hazaar log rabies se marte hain, aur WHO ka hadaf hai Zero by 30."
**On-screen text:** 1,000–5,000 deaths/year in Pakistan · 129 deaths, none got PEP · 83–88% facilities without vaccine

### Scene 3: The gap and the solution
**Image:** `03-solution-workflow.png` · 1:05–1:35 · Focus: steps 1 → 8 left to right
**Voice-over:**
"Masla yeh nahi ke ilaaj nahi hai. Masla yeh hai ke family ko pata hi nahi hota ke vaccine kahan milegi. Koi public database nahi jo bataye ke kis hospital mein abhi stock hai. Aur koi tool nahi jo vaccine dhoondne se le kar aakhri dose tak poora safar sambhale.
PEPilot yahi karta hai. Ek AI agent, ek kaam: kaatne se le kar aakhri dose tak. Report lena, foran first aid, vaccine dhoondna, booking, doctor ka faisla, har dose ki yaad dehani, aur One Health data."
**On-screen text:** One agent. One job: bite to last dose.

### Scene 4: The family opens the chat
**Image:** `04-family-opens-web-chat.png` · 1:35–1:50 · Focus: "کتے نے کاٹا ہے؟" and the three buttons
**Voice-over:**
"Shikarpur ke ek gaon mein, shaam saat baje, ek maa ke aath saal ke bete ko awara kutte ne kaat liya. Woh WhatsApp ya hamari web chat kholti hai. Koi app install nahi, koi sign-up nahi. Woh likh sakti hai, Urdu mein voice note bhej sakti hai, ya apni location share kar sakti hai."
**On-screen text:** WhatsApp or web chat · no app, no sign-up · Urdu voice notes

### Scene 5: First aid in seconds
**Image:** `05-family-reports-bite-first-aid.png` · 1:50–2:15 · Focus: the first-aid bubble, then "Listen"
**Voice-over:**
"Woh Roman Urdu mein likhti hai. Seconds mein usay WHO ki first aid hidayat milti hai: zakhm ko sabun aur behte paani se pandrah minute dhoyein, mirch ya tel na lagayein. Yeh message AI nahi, code bhejta hai, taake AI band bhi ho to yeh hidayat zaroor pohanche.
Phir AI agent sirf wohi poochta hai jo missing hai, aur saath hi hospitals se vaccine ka poochna shuru kar deta hai. Jo log parh nahi sakte, woh 'Listen' daba kar message sun sakte hain."
**On-screen text:** WHO first aid in seconds · AI asks only what is missing · Listen button

### Scene 6: The agent's live plan
**Image:** `06-dashboard-case-vaccine-search.png` · 2:15–2:45 · Focus: right panel "Agent activity", then the vaccine search card
**Voice-over:**
"Yeh hai staff ka dashboard. Daayein taraf aap AI agent ka har qadam live dekh sakte hain: usne report record ki, qareeb ke jo hospitals is waqt khule hain unhein dhoonda, aur sab se ek saath vaccine ka poocha. Isay hum 'stock race' kehte hain: jo hospital pehle haan kahe, wohi book hota hai. Hamari evaluation mein report se hospitals tak sawal pohanchne mein sirf 2.8 second lage."
**On-screen text:** Agentic AI: plans, uses tools, acts · stock race: first YES wins

### Scene 7: The hospital answers with one tap
**Image:** `07-hospital-phone-stock-check.png` · 2:45–3:00 · Focus: the green "ARV available" button
**Voice-over:**
"Hospital ke focal person ke phone par seedha sawal aata hai: kya is waqt anti-rabies vaccine maujood hai? Sirf ek tap: haan ya na. Sirf usi hospital ka phone jawab de sakta hai."
**On-screen text:** One-tap YES / NO from the hospital

### Scene 8: Booked, with directions
**Image:** `08-family-gets-hospital-and-directions.png` · 3:00–3:15 · Focus: the booking message and map link
**Voice-over:**
"Haan aate hi family ko hospital ka naam, faasla, pohanchne ka waqt aur Google Maps ka rasta mil jaata hai, aur hospital ko pehle se pata hota hai ke mareez aa raha hai. Ab ghanton hospital se hospital bhatakne ki zaroorat nahi."
**On-screen text:** Confirmed vaccine · distance, ETA, directions

### Scene 9: The clinician is in command
**Image:** `09-clinician-decision-needed.png` · 3:15–3:35 · Focus: the purple "Clinician decision needed" card
**Voice-over:**
"Ab sab se ahem baat. Koi bhi medical faisla AI nahi karta. Zakhm ki category, immunoglobulin aur vaccine ka schedule sirf doctor chunta hai. Jab tak doctor approve na kare, AI course schedule kar hi nahi sakta. Yeh rule prompt mein nahi, code mein likha hai."
**On-screen text:** Human approval point · the AI never makes medical decisions

### Scene 10: Approve from the phone
**Image:** `10-clinician-approves-on-phone.png` · 3:35–3:50 · Focus: the approval form
**Voice-over:**
"Doctor ko dashboard par baithne ki zaroorat nahi. Unhein ek mehfooz link milta hai jo sirf isi case ke liye kaam karta hai. Ek screen, faisla, aur bas."
**On-screen text:** Secure, case-specific approval link

### Scene 11: The course is scheduled
**Image:** `11-course-scheduled-dashboard.png` · 3:50–4:05 · Focus: the dose tiles Day 0, Day 3, Day 7
**Voice-over:**
"Doctor ke faisle ke baad AI agent poora course schedule kar deta hai: Day 0, Day 3, Day 7. Har dose ka status dashboard par nazar aata hai."
**On-screen text:** Every dose tracked

### Scene 12: The family gets the dates
**Image:** `12-family-gets-dose-dates.png` · 4:05–4:20 · Focus: the schedule message
**Voice-over:**
"Family ko apni saari tareekhein mil jaati hain, aur har dose se pehle shaam ko aur usi din subah yaad dehani aati hai. Research ke mutabiq phone reminder se course poora karne ka imkaan taqreeban teen guna barh jaata hai."
**On-screen text:** Reminders the evening before and the morning of each dose

### Scene 13: A missed dose, understood
**Image:** `13-missed-dose-money-escalation.png` · 4:20–4:45 · Focus: the "Needs a person" card and missed dose
**Voice-over:**
"Lahore mein ek family ki Day 3 ki dose reh gayi. PEPilot sirf reminder nahi bhejta, woh poochta hai: kya mushkil pesh aayi? Family ne kaha, 'rickshaw ke paise nahi the'. AI ne wajah samjhi, dose dobara book ki, aur insaan ko alert kiya ke kiraye ki madad ya Lady Health Worker ka intezam karein."
**On-screen text:** Asks why · re-books · escalates money and transport problems to a person

### Scene 14: Danger signs go straight to humans
**Image:** `14-danger-sign-emergency.png` · 4:45–5:00 · Focus: the escalated status and emergency message
**Voice-over:**
"Agar family 'paani se dar' jaisi khatarnak alamat batati hai, to AI ka intezar nahi hota. Foran emergency ka message jaata hai aur case insaan ke hawale ho jaata hai. Medical sawalon ka jawab bhi AI kabhi nahi deta, woh doctor ko jaate hain."
**On-screen text:** Danger sign → emergency + human · medical questions → doctor

### Scene 15: When nobody has stock
**Image:** `15-quetta-no-stock-referral.png` · 5:00–5:15 · Focus: the two failed rounds and the referral
**Voice-over:**
"Quetta mein qareeb ke kisi hospital mein vaccine nahi thi. AI ne haar nahi maani: pehle talaash ka daaira barhaya, aur jab do rounds mein bhi stock na mila to family ko qareeb tareen bare hospital ke rabies clinic bheja aur insaan ko alert kiya."
**On-screen text:** Widens the search · then refers and alerts a human

### Scene 16: The human inbox
**Image:** `16-human-inbox.png` · 5:15–5:25 · Focus: the inbox rows
**Voice-over:**
"Jo kaam insaan ke karne ka hai, woh yahan Human inbox mein mosool hota hai, ek wazeh mashware ke saath."
**On-screen text:** Every hand-off in one inbox

### Scene 17: The whole country at a glance
**Image:** `17-overview-dashboard.png` · 5:25–5:40 · Focus: KPI cards, then the cases table
**Voice-over:**
"Overview par saare cases ek nazar mein: kitne active hain, vaccine kitni der mein mili, kitni doses lag chuki hain, aur kis ko insaan ki zaroorat hai. PEPilot poore Pakistan mein kaam karta hai: 48 districts, har subay mein."
**On-screen text:** Nationwide: 48 districts · every province

### Scene 18: One Health surveillance
**Image:** `18-surveillance-hotspots.png` · 5:40–6:05 · Focus: the Lahore hotspot circle and "Alert animal-control team"
**Voice-over:**
"Aur ab woh cheez jis par koi dhyan nahi deta. Rabies sirf insaan ke ilaaj se khatam nahi hoti, kutton ki vaccination se khatam hoti hai. PEPilot dekhta hai ke kahan kam faasle mein zyada log kaate gaye. Lahore mein chaar kaatne teen kilometer ke andar hue: yeh hotspot hai. Ek click se animal-control aur dog-vaccination team ko alert. Aur poora bite registry CSV mein district health office ko diya ja sakta hai."
**On-screen text:** Bite hotspots → dog-vaccination teams · exportable bite registry

### Scene 19: Vaccine stock-out map
**Image:** `19-hospitals-stockout-rates.png` · 6:05–6:15 · Focus: the stock-out rate column
**Voice-over:**
"Har hospital ka pichle saat din ka stock-out rate bhi yahan hai: yeh woh data hai jo aaj Pakistan mein kahin jama nahi hota."
**On-screen text:** Stock-out rate per hospital, last 7 days

### Scene 20: Measured, not claimed
**Image:** `20-agent-evaluation.png` · 6:15–6:35 · Focus: 5/5, 17/17, 2.8 s
**Voice-over:**
"Hum sirf dawa nahi karte, hum naapte hain. Evaluation page asli AI agent par paanch haqeeqi scenarios chalata hai: aam case, stock na hona, location na batana, medical sawal, aur khatarnak alamat. Nateeja: paanch mein se paanch, sattarah mein se sattarah checks pass."
**On-screen text:** 5/5 scenarios · 17/17 checks · 2.8 s to start the search

### Scene 21: Architecture
**Image:** `21-architecture.png` · 6:35–6:55 · Focus: the three middle boxes top to bottom
**Voice-over:**
"Architecture simple aur mehfooz hai. Pehle safety guards, jo code mein hain. Phir ek AI agent jo tools istemal karta hai. Aur in tools ke andar ek state machine hai jo tay karti hai ke kya allowed hai. AI faisla karta hai ke kya karna hai, code tay karta hai ke kya karne ki ijazat hai. Ek agent, das nahi, aur har qadam log hota hai."
**On-screen text:** The AI decides what to do · code decides what is allowed

### Scene 22: Tech stack
**Image:** `22-tech-stack.png` · 6:55–7:10 · Focus: the table rows
**Voice-over:**
"Tech stack: Python aur FastAPI, SQLite database, Groq aur Google Gemini ke free AI models, Urdu voice ke liye Whisper, WhatsApp Cloud API aur web chat, aur Render par deployment. Chalane ka kharcha: zero."
**On-screen text:** Python · FastAPI · SQLite · Groq · Gemini · WhatsApp · Render · $0

### Scene 23: Results
**Image:** `23-results.png` · 7:10–7:20 · Focus: the stat cards
**Voice-over:**
"159 synthetic hospitals, 48 districts, pandrah mein se pandrah safety checks, aur AI ka koi bhi medical faisla nahi."
**On-screen text:** 0 medical decisions made by the AI

### Scene 24: Closing
**Image:** `24-team.png` · 7:20–7:40 · Focus: the name, then the links
**Voice-over:**
"Har cheez, yani code, research, references, architecture aur setup guide, hamari GitHub repository aur documentation mein mojood hai. Yeh project maine, Iftikhar Ali ne, akele banaya hai, team OneMan Army. Rabies symptoms ke baad jaan le leti hai, lekin waqt par PEP shuru ho jaye to bachao mumkin hai. PEPilot yahi yaqeeni banata hai, aur doctor hamesha command mein rehta hai. Shukriya."
**On-screen text:** pepilot.onrender.com · github.com/Iftikhar2004/PEPilot · Team OneMan Army

---

## 3. Sources mentioned in the voice-over
All numbers come from the README's [References](../../README.md#15-references) section:
Dawn (2025, 2019); PMC 2025 study (~1,037 deaths/yr); Salahuddin et al. 2023 (Trans R Soc Trop Med Hyg);
Siddiqui et al. 2021 (J Med Virol); Ahmed et al. 2020 (BMC Public Health); Tamanna et al. 2023 (PLOS Global
Public Health); Chuchu et al. 2023 (Vaccines); WHO, FAO & WOAH 2018 (*Zero by 30*).
Evaluation figures (5/5, 17/17, 2.8 s) come from the live Evaluation page (`docs/screenshots/20-agent-evaluation.png`).

## 4. Honesty notes (keep these true in the video)
- Hospitals, patients and stock shown are **synthetic demo data**.
- PEPilot is a navigation and follow-up tool, **not** a medical advisor.
- A field pilot with a partner rabies clinic is the next step before any real-world claim.
