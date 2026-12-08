// PEPilot web chat: a WhatsApp-style page for families (and testers) on any phone browser.
// Text, Urdu voice notes, location, and one-tap buttons. Polls the server for new messages.
import { hydrateIcons, icon } from "./icons.js";
import { bilingual, clean, h, time, toast } from "./ui.js";

const $ = (s) => document.querySelector(s);
const thread = $("#thread");
const list = $("#messages");

function chatId() {
  const linked = new URLSearchParams(location.hash.slice(1)).get("id");  // demo/screenshots: /chat#id=web-...
  if (linked && /^web-[0-9a-f]{24,64}$/.test(linked)) localStorage.setItem("pepilot_chat_id", linked);
  let id = localStorage.getItem("pepilot_chat_id");
  if (!id) {
    const bytes = crypto.getRandomValues(new Uint8Array(16));
    id = "web-" + Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
    localStorage.setItem("pepilot_chat_id", id);
  }
  return id;
}
const CHAT = chatId();
const answered = new Set(JSON.parse(localStorage.getItem("pepilot_answered") || "[]"));
let lastId = 0;
let waitingSince = 0;

async function post(path, body, isForm = false) {
  const res = await fetch(`/api/chat/${CHAT}/${path}`, {
    method: "POST",
    headers: isForm ? {} : { "Content-Type": "application/json" },
    body: isForm ? body : JSON.stringify(body),
  });
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || res.statusText);
  return res.json();
}

const scrollDown = () => { thread.scrollTop = thread.scrollHeight; };
const logo = (size = 28) => h("span", { class: "avatar brand sm" }, h("img", { src: "/static/img/logo.svg", alt: "", width: size, height: size }));

function setTyping(on) {
  waitingSince = on ? Date.now() : 0;
  $("#typing").classList.toggle("hidden", !on);
  if (on) scrollDown();
}

function hideHero() { $("#hero").classList.add("hidden"); }

// ---------------------------------------------------------------- rendering
const BUTTON_STYLE = { yes: ["ok", "check"], yesrig: ["ok", "badge-check"], no: ["no", "x"] };

function messageNode(m) {
  const mine = m.direction === "in";
  const bubble = h("div", { class: `msg ${mine ? "mine" : "theirs"}`, "data-id": m.id }, bilingual(m.text));
  if (!mine && m.buttons) {
    const flat = m.buttons.flat();
    const done = flat.find((b) => answered.has(b.data));
    if (done) bubble.append(h("div", { class: "done" }, icon("circle-check", { size: 16 }), clean(done.text)));
    else {
      const box = h("div", { class: "btns" });
      for (const b of flat) {
        const [cls, ic] = BUTTON_STYLE[b.data.split(":").pop()] || ["", "chevron-right"];
        box.append(h("button", { type: "button", class: `btn ${cls}`, onclick: () => pressButton(b, box) }, icon(ic, { size: 16, stroke: 2.4 }), clean(b.text).trim()));
      }
      bubble.append(box);
    }
  }
  bubble.append(h("div", { class: "meta" },
    mine ? null : h("button", { type: "button", class: "listen", title: "Listen · سنیں", onclick: () => listen(m.text) }, icon("volume-2", { size: 14 }), "Listen"),
    time(m.created_at), mine ? icon("check-check", { size: 13 }) : null));
  return h("div", { class: `msg-row ${mine ? "mine" : ""}` }, mine ? null : logo(), bubble);
}

// Read a message aloud (Urdu paragraph with an Urdu voice, English with an English voice) for low-literacy families.
function listen(text) {
  if (!("speechSynthesis" in window)) return toast("This phone cannot read aloud", "warn");
  speechSynthesis.cancel();
  const voices = speechSynthesis.getVoices();
  for (const para of clean(text).split(/\n\n+/).map((p) => p.trim()).filter(Boolean)) {
    const urdu = /[\u0600-\u06FF]/.test(para);
    const u = new SpeechSynthesisUtterance(para);
    u.lang = urdu ? "ur-PK" : "en-US";
    u.voice = voices.find((v) => v.lang.toLowerCase().startsWith(urdu ? "ur" : "en")) || null;
    u.rate = urdu ? 0.9 : 1;
    speechSynthesis.speak(u);
  }
}

async function pressButton(b, box) {
  for (const btn of box.querySelectorAll("button")) btn.disabled = true;
  try {
    const { result } = await post("button", { data: b.data });
    if (result.startsWith("Recorded")) {
      answered.add(b.data);
      localStorage.setItem("pepilot_answered", JSON.stringify([...answered]));
      box.replaceWith(h("div", { class: "done" }, icon("circle-check", { size: 16 }), clean(b.text)));
      toast("Answer recorded", "ok");
    } else {
      toast(result, "warn");
      for (const btn of box.querySelectorAll("button")) btn.disabled = false;
    }
  } catch (e) {
    toast(e.message, "warn");
    for (const btn of box.querySelectorAll("button")) btn.disabled = false;
  }
}

async function poll() {
  try {
    const res = await fetch(`/api/chat/${CHAT}/messages?after=${lastId}`);
    if (!res.ok) return;
    const msgs = await res.json();
    if (!msgs.length) {
      if (waitingSince && Date.now() - waitingSince > 45000) setTyping(false);
      return;
    }
    hideHero();
    for (const p of list.querySelectorAll(".pending")) p.closest(".msg-row").remove();
    for (const m of msgs) { list.append(messageNode(m)); lastId = Math.max(lastId, m.id); }
    if (msgs.some((m) => m.direction === "out")) setTyping(false);
    scrollDown();
  } catch { /* offline for a moment: try again next tick */ }
}

function pending(content) {
  hideHero();
  const bubble = h("div", { class: "msg mine pending" }, content);
  list.append(h("div", { class: "msg-row mine" }, bubble));
  scrollDown();
}

async function sendText(text) {
  text = text.trim();
  if (!text) return;
  pending(bilingual(text));
  setTyping(true);
  try { await post("message", { text }); } catch (e) { toast(e.message, "warn"); setTyping(false); }
  poll();
}

// ---------------------------------------------------------------- location
function shareLocation() {
  if (!navigator.geolocation) return toast("Location is not available on this phone", "warn");
  toast("Getting your location…");
  navigator.geolocation.getCurrentPosition(async (pos) => {
    const { latitude, longitude } = pos.coords;
    pending(h("p", {}, icon("map-pin", { size: 15 }), ` ${latitude.toFixed(4)}, ${longitude.toFixed(4)}`));
    setTyping(true);
    try { await post("message", { lat: latitude, lng: longitude }); } catch (e) { toast(e.message, "warn"); setTyping(false); }
    poll();
  }, () => toast("Location permission denied. Type your village name instead.", "warn"), { enableHighAccuracy: true, timeout: 15000 });
}

// ---------------------------------------------------------------- voice notes
let recorder = null;
let chunks = [];
let recTimer = null;

async function toggleVoice() {
  const btn = $("#micBtn");
  if (recorder && recorder.state === "recording") { recorder.stop(); return; }
  if (!navigator.mediaDevices?.getUserMedia) return toast("Voice notes need https on this phone", "warn");
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    recorder = new MediaRecorder(stream);
    chunks = [];
    recorder.ondataavailable = (e) => chunks.push(e.data);
    recorder.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      clearInterval(recTimer);
      btn.classList.remove("rec");
      btn.replaceChildren(icon("mic", { size: 19 }));
      $("#recTime").classList.add("hidden");
      $("#input").placeholder = "یہاں لکھیں · Type here";
      const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
      pending(h("p", {}, icon("audio-lines", { size: 15 }), " Voice note"));
      setTyping(true);
      const form = new FormData();
      form.append("audio", blob, "voice." + (blob.type.includes("mp4") ? "m4a" : blob.type.includes("ogg") ? "ogg" : "webm"));
      try { await post("voice", form, true); } catch (e) { toast(e.message, "warn"); setTyping(false); }
      poll();
    };
    recorder.start();
    btn.classList.add("rec");
    btn.replaceChildren(icon("square", { size: 16 }));
    const started = Date.now();
    $("#recTime").classList.remove("hidden");
    $("#input").placeholder = "Recording… tap stop to send";
    recTimer = setInterval(() => {
      const s = Math.floor((Date.now() - started) / 1000);
      $("#recTime").textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
    }, 250);
  } catch {
    toast("Microphone permission denied", "warn");
  }
}

// ---------------------------------------------------------------- wiring
$("#composer").addEventListener("submit", (e) => {
  e.preventDefault();
  const v = $("#input").value;
  $("#input").value = "";
  sendText(v);
});
$("#locBtn").addEventListener("click", shareLocation);
$("#micBtn").addEventListener("click", toggleVoice);
$("#heroLoc").addEventListener("click", shareLocation);
$("#heroVoice").addEventListener("click", toggleVoice);
$("#heroType").addEventListener("click", () => $("#input").focus());

const menu = $("#menu");
$("#menuBtn").addEventListener("click", () => {
  const open = menu.classList.toggle("hidden") === false;
  $("#menuBtn").setAttribute("aria-expanded", String(open));
});
menu.addEventListener("click", (e) => {
  const cmd = e.target.closest("[data-cmd]")?.dataset.cmd;
  if (cmd) { menu.classList.add("hidden"); sendText(cmd); }
});
document.addEventListener("click", (e) => {
  if (!menu.contains(e.target) && !e.target.closest("#menuBtn")) menu.classList.add("hidden");
});

const QUICK = [
  ["کتے نے کاٹا", "message-square-text", "Mere bachay ko kutte ne kaata hai", true],
  ["Shikarpur", "map-pin", "Shikarpur", false],
  ["پیسے نہیں تھے", "circle-alert", "rickshaw ke paise nahi the", true],
  ["بھول گئے", "history", "bhool gaye the", true],
];
$("#chips").replaceChildren(...QUICK.map(([label, ic, text, urdu]) =>
  h("button", { type: "button", class: `btn sm ghost ${urdu ? "urdu-chip" : ""}`, onclick: () => sendText(text) }, icon(ic, { size: 14 }), label)));

// ---------------------------------------------------------------- boot
(async function boot() {
  hydrateIcons();
  try {
    const meta = await (await fetch("/api/chat/meta")).json();
    const hospitalMode = new URLSearchParams(location.hash.slice(1)).get("role") === "hospital";
    if (!hospitalMode) list.append(h("div", { class: "msg-row welcome" }, logo(), h("div", { class: "msg theirs" }, bilingual(meta.welcome))));
    if (meta.demo_mode && meta.facilities.length) {
      $("#demoTools").classList.remove("hidden");
      $("#facGrid").replaceChildren(...meta.facilities.map((f) =>
        h("button", { class: "fac-btn", "data-cmd": `facility ${f.code}` }, icon("hospital", { size: 15 }),
          h("span", {}, h("b", {}, f.code), " ", f.name.replace(" (synthetic)", "").replace("Demo ", "")))));
    }
    if (hospitalMode && meta.facilities.length) {
      hideHero();
      list.append(h("div", { class: "msg-row" }, logo(), h("div", { class: "msg theirs picker" },
        h("p", {}, "You are a hospital's focal person. Choose your hospital, then stock checks will arrive here with one-tap answers."),
        h("div", { class: "fac-grid" }, ...meta.facilities.map((f) => h("button", { class: "fac-btn", type: "button",
          onclick: () => sendText(`facility ${f.code}`) }, icon("hospital", { size: 15 }),
          h("span", {}, f.name.replace(" (synthetic)", "").replace("Demo ", ""))))))));
    }
  } catch { /* keep going */ }
  await poll();
  setInterval(() => { if (!document.hidden) poll(); }, 2000);
})();
