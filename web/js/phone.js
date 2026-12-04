// Family phone simulator: shows exactly what the family received, and lets you type as the family.
import { bilingual, h, time } from "./ui.js";

export const DEMO_LINES = [
  ["Bite report", "Shikarpur. Mere 8 saal ke bete ko awara kutte ne taang pe kaata, khoon nikal raha hai"],
  ["Urdu report", "میرے بیٹے کو گلی کے کتے نے ہاتھ پر کاٹا ہے، خون نکل رہا ہے، وہ 6 سال کا ہے"],
  ["Missed: money", "rickshaw ke paise nahi the"],
  ["Missed: forgot", "bhool gaye the, maaf kijiye"],
  ["Medical question", "kya bukhar normal hai?"],
  ["Danger sign", "bachay ko pani se dar lag raha hai"],
];

export function renderChat(detail) {
  const chat = document.getElementById("chat");
  const mode = document.getElementById("phoneMode");
  if (!detail) {
    chat.replaceChildren(h("div", { class: "muted small", style: "text-align:center;margin-top:30%" },
      "New report: type what the family would send (or tap a quick line below)."));
    mode.textContent = "simulated · new case";
    return;
  }
  mode.textContent = detail.channel === "sim" ? `simulated · ${detail.code}` : `real ${detail.channel === "whatsapp" ? "WhatsApp" : "Telegram"} chat (mirrored) · ${detail.code}`;
  const msgs = detail.messages.filter((m) => m.party === "family");
  chat.replaceChildren(...msgs.map((m) => h("div", { class: `bubble ${m.direction}` },
    bilingual(m.text),
    h("span", { class: "tpl" }, `${time(m.created_at)}${m.template_id ? " · template: " + m.template_id : ""}${m.delivered ? "" : " · ⚠ not delivered" + (m.error ? ": " + m.error.slice(0, 90) : "")}`))));
  chat.scrollTop = chat.scrollHeight;
}

export function renderQuick(onPick) {
  const q = document.getElementById("quick");
  q.replaceChildren(...DEMO_LINES.map(([label, text]) => h("button", { type: "button", title: text, onclick: () => onPick(text) }, label)));
}
