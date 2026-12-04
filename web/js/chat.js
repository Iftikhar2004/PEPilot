// PEPilot web chat: a WhatsApp-style page for families (and judges) on any phone browser.
// Text, Urdu voice notes, location, and one-tap buttons. Polls the server for new messages.
import { bilingual, h, time, toast } from "./ui.js";

const $ = (s) => document.querySelector(s);
const thread = $("#thread");

function chatId() {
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
let welcomeShown = false;

async function post(path, body, isForm = false) {
  const res = await fetch(`/api/chat/${CHAT}/${path}`, {
    method: "POST",
    headers: isForm ? {} : { "Content-Type": "application/json" },
    body: isForm ? body : JSON.stringify(body),
  });
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || res.statusText);
  return res.json();
}

function scrollDown() { thread.scrollTop = thread.scrollHeight; }

function bubble(m) {
  if (m.party === "system" && m.direction === "in") {
    return h("div", { class: "msg out" }, bilingual(m.text), h("span", { class: "t" }, time(m.created_at)));
  }
  const mine = m.direction === "in";
  const node = h("div", { class: `msg ${mine ? "out" : "in"}`, "data-id": m.id }, bilingual(m.text));
  if (!mine && m.buttons) {
    const flat = m.buttons.flat();
    const done = flat.some((b) => answered.has(b.data));
    const box = h("div", { class: "btns" });
    if (done) box.append(h("div", { class: "done" }, "✔ Answer recorded"));
    else for (const b of flat) box.append(h("button", { type: "button", onclick: () => pressButton(b, box) }, b.text));
    node.append(box);
  }
  node.append(h("span", { class: "t" }, time(m.created_at)));
  return node;
}

async function pressButton(b, box) {
  for (const btn of box.querySelectorAll("button")) btn.disabled = true;
  try {
    const { result } = await post("button", { data: b.data });
    toast(result);
    if (result.startsWith("Recorded")) {
      answered.add(b.data);
      localStorage.setItem("pepilot_answered", JSON.stringify([...answered]));
      box.replaceChildren(h("div", { class: "done" }, `✔ ${b.text}`));
    } else for (const btn of box.querySelectorAll("button")) btn.disabled = false;
  } catch (e) {
    toast(`⚠ ${e.message}`);
    for (const btn of box.querySelectorAll("button")) btn.disabled = false;
  }
}

async function poll() {
  try {
    const res = await fetch(`/api/chat/${CHAT}/messages?after=${lastId}`);
    if (res.ok) {
      const msgs = await res.json();
      if (msgs.length) {
        for (const p of thread.querySelectorAll(".pending")) p.remove();
        for (const m of msgs) { thread.append(bubble(m)); lastId = Math.max(lastId, m.id); }
        scrollDown();
      }
    }
  } catch { /* offline for a moment: try again next tick */ }
}

function pending(text) {
  thread.append(h("div", { class: "msg out pending" }, bilingual(text)));
  scrollDown();
}

async function sendText(text) {
  text = text.trim();
  if (!text) return;
  pending(text);
  try { await post("message", { text }); } catch (e) { toast(`⚠ ${e.message}`); }
  poll();
}

// ---------------------------------------------------------------- location
$("#locBtn").addEventListener("click", () => {
  if (!navigator.geolocation) return toast("Location not available on this phone");
  toast("📍 Getting your location…");
  navigator.geolocation.getCurrentPosition(async (pos) => {
    pending(`📍 ${pos.coords.latitude.toFixed(4)}, ${pos.coords.longitude.toFixed(4)}`);
    try { await post("message", { lat: pos.coords.latitude, lng: pos.coords.longitude }); } catch (e) { toast(`⚠ ${e.message}`); }
    poll();
  }, () => toast("Location permission denied. Type your village name instead."), { enableHighAccuracy: true, timeout: 15000 });
});

// ---------------------------------------------------------------- voice notes
let recorder = null;
let chunks = [];
$("#micBtn").addEventListener("click", async () => {
  const btn = $("#micBtn");
  if (recorder && recorder.state === "recording") { recorder.stop(); return; }
  if (!navigator.mediaDevices?.getUserMedia) return toast("Voice notes are not supported in this browser");
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    recorder = new MediaRecorder(stream);
    chunks = [];
    recorder.ondataavailable = (e) => chunks.push(e.data);
    recorder.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      btn.classList.remove("recording");
      btn.textContent = "🎤";
      const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
      pending("🎤 …");
      const form = new FormData();
      form.append("audio", blob, "voice." + (blob.type.includes("mp4") ? "m4a" : blob.type.includes("ogg") ? "ogg" : "webm"));
      try { await post("voice", form, true); } catch (e) { toast(`⚠ ${e.message}`); }
      poll();
    };
    recorder.start();
    btn.classList.add("recording");
    btn.textContent = "■";
    toast("Recording… tap ■ to send");
  } catch {
    toast("Microphone permission denied");
  }
});

// ---------------------------------------------------------------- composer, menu, quick replies
$("#composer").addEventListener("submit", (e) => {
  e.preventDefault();
  const v = $("#input").value;
  $("#input").value = "";
  sendText(v);
});
$("#menuBtn").addEventListener("click", () => $("#menu").classList.toggle("hidden"));
$("#menu").addEventListener("click", (e) => {
  const cmd = e.target.closest("button[data-cmd]")?.dataset.cmd;
  if (cmd) { $("#menu").classList.add("hidden"); sendText(cmd); }
});

const QUICK = [
  ["کتے نے کاٹا ہے", "Mere bachay ko kutte ne kaata hai"],
  ["Shikarpur", "Shikarpur"],
  ["پیسے نہیں تھے", "rickshaw ke paise nahi the"],
  ["بھول گئے", "bhool gaye the"],
];
$("#chips").replaceChildren(...QUICK.map(([label, text]) => h("button", { type: "button", onclick: () => sendText(text) }, label)));

// ---------------------------------------------------------------- boot
(async function boot() {
  try {
    const meta = await (await fetch("/api/chat/meta")).json();
    if (!welcomeShown) {
      thread.append(h("div", { class: "msg in" }, bilingual(meta.welcome)));
      welcomeShown = true;
    }
    if (meta.demo_mode && meta.facilities.length) {
      $("#demoTools").classList.remove("hidden");
      $("#facGrid").replaceChildren(...meta.facilities.map((f) =>
        h("button", { "data-cmd": `facility ${f.code}` }, `🏥 ${f.code} · ${f.name.replace(" (synthetic)", "")}`)));
    }
  } catch { /* keep going */ }
  await poll();
  setInterval(() => { if (!document.hidden) poll(); }, 2000);
})();
