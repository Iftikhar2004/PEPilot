// Conversation tab (what the family received) and the quick lines for the New report simulator.
import { bilingual, h, icon, time } from "./ui.js";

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
  const msgs = detail.messages.filter((m) => m.party === "family");
  if (!msgs.length) {
    chat.replaceChildren(h("div", { class: "empty-note" }, icon("message-square-text", { size: 24 }), "No messages yet."));
  } else {
    chat.replaceChildren(...msgs.map((m) => h("div", { class: `bubble ${m.direction}` },
      bilingual(m.text),
      h("div", { class: "meta" }, time(m.created_at),
        m.delivered ? (m.direction === "out" ? icon("check-check", { size: 12 }) : null)
          : h("span", { class: "warn" }, icon("circle-alert", { size: 12 }), " not delivered")))));
  }
  chat.scrollTop = chat.scrollHeight;
  document.getElementById("composer").classList.toggle("hidden", detail.channel !== "sim");
}

export function renderQuick(onPick) {
  document.getElementById("quick").replaceChildren(...DEMO_LINES.map(([label, text]) =>
    h("button", { type: "button", class: "btn sm", title: text, onclick: () => onPick(text) }, label)));
}
