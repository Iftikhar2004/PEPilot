// Family phone simulator: shows exactly what the family received, and lets staff type as the family.
import { bilingual, h, icon, time } from "./ui.js";

export const DEMO_LINES = [
  ["Bite report", "message-square-text", "Shikarpur. Mere 8 saal ke bete ko awara kutte ne taang pe kaata, khoon nikal raha hai"],
  ["Urdu report", "languages", "میرے بیٹے کو گلی کے کتے نے ہاتھ پر کاٹا ہے، خون نکل رہا ہے، وہ 6 سال کا ہے"],
  ["Missed: money", "circle-alert", "rickshaw ke paise nahi the"],
  ["Missed: forgot", "history", "bhool gaye the, maaf kijiye"],
  ["Medical question", "thermometer", "kya bukhar normal hai?"],
  ["Danger sign", "siren", "bachay ko pani se dar lag raha hai"],
];

export function renderChat(detail) {
  const chat = document.getElementById("chat");
  const mode = document.getElementById("phoneMode");
  if (!detail) {
    chat.replaceChildren(h("div", { class: "empty-note" }, icon("smartphone", { size: 26 }),
      "New report: type what the family would send, or tap a quick line below."));
    mode.textContent = "Simulator · new case";
    return;
  }
  mode.textContent = detail.channel === "sim" ? `Simulator · ${detail.code}`
    : `${detail.channel === "whatsapp" ? "WhatsApp" : "Web chat"} (mirrored) · ${detail.code}`;
  const msgs = detail.messages.filter((m) => m.party === "family");
  chat.replaceChildren(...msgs.map((m) => h("div", { class: `bubble ${m.direction}` },
    bilingual(m.text),
    h("div", { class: "meta" },
      time(m.created_at),
      m.template_id ? h("span", {}, `· ${m.template_id}`) : null,
      m.delivered ? (m.direction === "out" ? icon("check-check", { size: 12 }) : null)
        : h("span", { class: "warn" }, icon("circle-alert", { size: 12 }), ` not delivered${m.error ? ": " + m.error.slice(0, 80) : ""}`)))));
  chat.scrollTop = chat.scrollHeight;
}

export function renderQuick(onPick) {
  document.getElementById("quick").replaceChildren(...DEMO_LINES.map(([label, ic, text]) =>
    h("button", { type: "button", class: "btn sm ghost", title: text, onclick: () => onPick(text) }, icon(ic, { size: 13 }), label)));
}
