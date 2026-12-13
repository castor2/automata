const MODEL = (window.CHAT_CONFIG && window.CHAT_CONFIG.model) || "qwen3:8b";
const history = [];
const messages = document.getElementById("messages");
const form = document.getElementById("form");
const input = document.getElementById("input");
const button = form.querySelector("button");

function add(text, cls) {
  const el = document.createElement("div");
  el.className = "msg " + cls;
  el.textContent = text;
  messages.appendChild(el);
  messages.scrollTop = messages.scrollHeight;
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  add(text, "user");
  input.value = "";
  button.disabled = true;
  try {
    history.push({ role: "user", content: text });
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model: MODEL, messages: history, stream: false, think: false }),
    });
    if (!res.ok) throw new Error("HTTP " + res.status);
    const data = await res.json();
    const reply = (data.message && data.message.content) || "";
    history.push({ role: "assistant", content: reply });
    add(reply, "bot");
  } catch (err) {
    if (history.length && history[history.length - 1].role === "user") history.pop();
    add("오류: " + err.message, "error");
  } finally {
    button.disabled = false;
    input.focus();
  }
});
