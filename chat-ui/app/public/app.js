const messages = document.getElementById("messages");
const form = document.getElementById("form");
const input = document.getElementById("input");
const button = form.querySelector("button");
const history = [];

function scroll() { messages.scrollTop = messages.scrollHeight; }

function renderSources(el, sources) {
  if (!sources || !sources.length) return;
  const box = document.createElement("div");
  box.className = "sources";
  const label = document.createElement("div");
  label.textContent = "출처";
  box.appendChild(label);
  sources.forEach((s, i) => {
    if (!/^https?:\/\//i.test(s.url)) return;
    const a = document.createElement("a");
    a.href = s.url;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.textContent = "[" + (i + 1) + "] " + (s.title || s.url);
    box.appendChild(a);
  });
  el.appendChild(box);
}

function add(text, cls, sources) {
  const el = document.createElement("div");
  el.className = "msg " + cls;
  el.textContent = text;
  renderSources(el, sources);
  messages.appendChild(el);
  scroll();
  return el;
}

// 진행 과정 패널. 진행 중에는 펼쳐서 보여주고, 완료되면 답변 아래에 접어서 남긴다.
function createProgress() {
  const el = document.createElement("div");
  el.className = "msg bot progress";
  const title = document.createElement("div");
  title.className = "progress-title";
  const list = document.createElement("ol");
  el.append(title, list);
  messages.appendChild(el);
  const start = Date.now();
  const tick = setInterval(() => {
    title.textContent = "처리 중... " + ((Date.now() - start) / 1000).toFixed(0) + "초";
  }, 500);
  title.textContent = "처리 중... 0초";
  return {
    el, list,
    step(text) {
      const li = document.createElement("li");
      li.textContent = ((Date.now() - start) / 1000).toFixed(1) + "s  " + text;
      list.appendChild(li);
      scroll();
    },
    finish() {
      clearInterval(tick);
      return { total: ((Date.now() - start) / 1000).toFixed(1), list };
    },
  };
}

async function ask(onEvent) {
  const res = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages: history }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.error || "HTTP " + res.status);
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    let idx;
    while ((idx = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, idx).trim();
      buf = buf.slice(idx + 1);
      if (line) onEvent(JSON.parse(line));
    }
  }
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  add(text, "user");
  input.value = "";
  button.disabled = true;
  history.push({ role: "user", content: text });
  const progress = createProgress();
  let result = null;
  let error = null;
  let live = null; // 토큰이 도착하는 동안 채워지는 답변 말풍선
  try {
    await ask((ev) => {
      if (ev.type === "status") progress.step(ev.text);
      else if (ev.type === "token") {
        if (!live) {
          live = add("", "bot");
          progress.el.after(live);
        }
        live.textContent += ev.text;
        scroll();
      } else if (ev.type === "reset") {
        if (live) { live.remove(); live = null; }
      } else if (ev.type === "done") result = ev;
      else if (ev.type === "error") error = ev.error;
    });
    if (!result && !error) error = "응답이 중간에 끊겼습니다";
  } catch (err) {
    error = err.message;
  }
  const { total, list } = progress.finish();
  progress.el.remove();
  let bubble;
  if (result) {
    history.push({ role: "assistant", content: result.reply });
    if (live) { live.textContent = result.reply; bubble = live; }
    else bubble = add(result.reply, "bot");
    renderSources(bubble, result.sources);
  } else {
    history.pop();
    if (live) live.remove();
    bubble = add("오류: " + error, "error");
  }
  const details = document.createElement("details");
  details.className = "steps";
  const sum = document.createElement("summary");
  sum.textContent = "진행 과정 (총 " + total + "초)";
  details.append(sum, list);
  bubble.appendChild(details);
  button.disabled = false;
  input.focus();
  scroll();
});
