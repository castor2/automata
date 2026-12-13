import json
import os
import urllib.request
import urllib.error
import time
from datetime import datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse

from ddgs import DDGS

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://192.168.55.52:11434").rstrip("/")
CHAT_MODEL = os.environ.get("CHAT_MODEL", "qwen3:8b")
PORT = int(os.environ.get("PORT", "80"))
MAX_TOOL_ROUNDS = int(os.environ.get("MAX_TOOL_ROUNDS", "3"))
SEARCH_RESULTS = int(os.environ.get("SEARCH_RESULTS", "5"))
MAX_MESSAGES = 40
MAX_CONTENT = 8000

PUBLIC = Path(__file__).parent / "public"
STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "application/javascript; charset=utf-8"),
}

TOOLS = [{
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "Search the internet (DuckDuckGo) for current or factual information.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "search query"}},
            "required": ["query"],
        },
    },
}]


def system_prompt():
    return (
        "You are a helpful assistant. Answer in the user's language (Korean by default). "
        f"Today is {datetime.now().strftime('%Y-%m-%d (%A)')}. "
        "Use the web_search tool when the question needs current events or facts you are unsure about. "
        "When you use search results, cite them inline like [1], [2] using the result numbers. "
        "Do not invent facts or sources that are not in the results."
    )


def ollama_stream(messages, use_tools=True):
    """Ollama를 스트리밍으로 호출한다. ("token", 글자)들을 yield 하고 마지막에 ("message", 전체 메시지)를 yield 한다."""
    payload = {"model": CHAT_MODEL, "messages": messages, "stream": True, "think": False}
    if use_tools:
        payload["tools"] = TOOLS
    req = urllib.request.Request(
        OLLAMA_URL + "/api/chat", data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    content, tool_calls = "", []
    with urllib.request.urlopen(req, timeout=300) as r:
        for line in r:
            line = line.strip()
            if not line:
                continue
            chunk = json.loads(line)
            if chunk.get("error"):
                raise KeyError(chunk["error"])
            m = chunk.get("message") or {}
            if m.get("content"):
                content += m["content"]
                yield "token", m["content"]
            tool_calls.extend(m.get("tool_calls") or [])
            if chunk.get("done"):
                break
    msg = {"role": "assistant", "content": content}
    if tool_calls:
        msg["tool_calls"] = tool_calls
    yield "message", msg


SEARCH_BACKENDS = os.environ.get("SEARCH_BACKENDS", "auto,google,bing,brave").split(",")


def search_results(query):
    """백엔드를 순서대로 시도해 http(s) 링크가 있는 결과를 반환한다(광고용 상대경로 링크는 제외)."""
    last_err = None
    for backend in SEARCH_BACKENDS:
        try:
            raw = DDGS().text(query, max_results=SEARCH_RESULTS * 2, backend=backend.strip())
        except Exception as e:
            last_err = e
            continue
        good = [r for r in raw if urlparse(r.get("href", "")).scheme in ("http", "https")]
        if good:
            return good[:SEARCH_RESULTS]
    if last_err:
        raise last_err
    return []


def web_search(query, sources):
    """검색 후 모델에 전달할 텍스트를 반환하고 sources(전역 번호)에 결과를 누적한다."""
    try:
        results = search_results(query)
    except Exception as e:
        return f"Search failed: {e}"
    if not results:
        return "No results."
    lines = []
    for r in results:
        url = r["href"]
        sources.append({"title": r.get("title", url), "url": url})
        lines.append(f"[{len(sources)}] {r.get('title', '')}\n{url}\n{r.get('body', '')}")
    return "\n\n".join(lines)


def run_chat(history):
    """진행 상황 이벤트를 yield 한다. 마지막은 done 또는 error 이벤트."""
    def status(text):
        return {"type": "status", "text": text}

    yield status(f"질문을 받았습니다 (대화 {len(history)}개 메시지)")
    messages = [{"role": "system", "content": system_prompt()}] + history
    sources = []
    try:
        for round_no in range(1, MAX_TOOL_ROUNDS + 2):
            use_tools = round_no <= MAX_TOOL_ROUNDS
            yield status(f"{CHAT_MODEL} 호출 중... ({round_no}회차" + ("" if use_tools else ", 검색 한도 도달: 최종 답변 요청") + ")")
            t = time.time()
            msg, streamed = None, False
            for kind, val in ollama_stream(messages, use_tools):
                if kind == "token":
                    streamed = True
                    yield {"type": "token", "text": val}
                else:
                    msg = val
            calls = msg.get("tool_calls") or []
            dt = time.time() - t
            if calls and streamed:
                yield {"type": "reset"}  # 도구 호출 전에 흘러나온 텍스트는 버린다
            if not calls:
                yield status(f"{CHAT_MODEL} 응답 수신 ({dt:.1f}초): 최종 답변 생성")
                yield {"type": "done", "reply": msg.get("content", ""), "sources": sources}
                return
            queries = [str((c.get("function", {}).get("arguments") or {}).get("query", "")) for c in calls]
            yield status(f"{CHAT_MODEL} 응답 수신 ({dt:.1f}초): 웹 검색 요청 {queries}")
            messages.append(msg)
            for call in calls:
                fn = call.get("function", {})
                args = fn.get("arguments") or {}
                if fn.get("name") == "web_search" and args.get("query"):
                    q = str(args["query"])[:300]
                    yield status(f"DuckDuckGo 검색 중: {q}")
                    t = time.time()
                    before = len(sources)
                    out = web_search(q, sources)
                    n = len(sources) - before
                    if n:
                        yield status(f"DuckDuckGo 응답 수신 ({time.time() - t:.1f}초): 결과 {n}건")
                    else:
                        yield status(f"DuckDuckGo 응답 수신 ({time.time() - t:.1f}초): 결과 없음/실패")
                else:
                    out = "Unknown tool or missing query."
                messages.append({"role": "tool", "tool_name": fn.get("name", ""), "content": out})
            yield status(f"검색 결과를 {CHAT_MODEL}에 전달합니다")
    except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as e:
        yield {"type": "error", "error": f"model backend error: {e}"}


def clean_history(raw):
    if not isinstance(raw, list):
        raise ValueError("messages must be a list")
    out = []
    for m in raw[-MAX_MESSAGES:]:
        if isinstance(m, dict) and m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str):
            out.append({"role": m["role"], "content": m["content"][:MAX_CONTENT]})
    if not out or out[-1]["role"] != "user":
        raise ValueError("last message must be from user")
    return out


class Handler(BaseHTTPRequestHandler):
    def _json(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        entry = STATIC.get(urlparse(self.path).path)
        if not entry:
            return self._json(404, {"error": "not found"})
        data = (PUBLIC / entry[0]).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", entry[1])
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if urlparse(self.path).path != "/api/chat":
            return self._json(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 1_000_000:
                return self._json(413, {"error": "request too large"})
            history = clean_history(json.loads(self.rfile.read(length)).get("messages"))
        except (ValueError, AttributeError) as e:
            return self._json(400, {"error": str(e)})
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        try:
            for event in run_chat(history):
                self.wfile.write(json.dumps(event, ensure_ascii=False).encode() + b"\n")
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass  # 클라이언트가 연결을 끊음


if __name__ == "__main__":
    print(f"listening on 0.0.0.0:{PORT} ollama={OLLAMA_URL} model={CHAT_MODEL}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
