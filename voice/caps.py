"""The route cap, in plain code: what a request must pass before any model is called.

Used by the local server (voice/server.py) and the deployed functions (api/ask.py, api/voice.py),
so both refuse the same things. Spec "November 30: hosting", behavior 34.

- A typed question longer than MAX_QUESTION_CHARS, or audio over MAX_AUDIO_BYTES: 413.
- An Origin header that is not this site's: 403. No Origin at all (curl) is let through:
  CORS keeps other web pages from using a visitor's browser; it does not stop scripts.
- More than RATE requests in WINDOW seconds from one IP: 429. Kept in this process's memory,
  so on a host with many instances it only slows one visitor on one warm instance. The real
  limit is the host's WAF rule, and the last one is the key's credit limit.
"""
import json
import os
import time
from collections import defaultdict, deque

MAX_QUESTION_CHARS = 500
MAX_AUDIO_BYTES = 4_000_000          # under Vercel's 4.5 MB request body limit, so the visitor gets our message
RATE, WINDOW = 10, 60.0
LOCAL_ORIGINS = {"http://localhost:8000", "http://127.0.0.1:8000"}
FORMATS = {"audio/webm": "webm", "audio/mpeg": "mp3", "audio/mp3": "mp3", "audio/wav": "wav", "audio/ogg": "ogg",
           "audio/x-wav": "wav", "audio/mp4": "m4a", "audio/x-m4a": "m4a", "audio/flac": "flac"}
ROUTES = ("/api/ask", "/api/voice")
BUDGET_MESSAGE = "this site's question budget is used up for now"


class RateLimiter:
    def __init__(self, rate: int = RATE, window: float = WINDOW):
        self.rate, self.window, self.hits = rate, window, defaultdict(deque)

    def allow(self, ip: str, now: float) -> bool:
        q = self.hits[ip]
        while q and q[0] <= now - self.window:
            q.popleft()
        if len(q) >= self.rate:
            return False
        q.append(now)
        for other in [k for k, v in self.hits.items() if k != ip and v and v[-1] <= now - self.window]:
            del self.hits[other]                     # forget idle addresses, so a warm instance's memory stays small
        return True


LIMITER = RateLimiter()


def allowed_origins(env=os.environ) -> set[str]:
    """localhost, the deployment's own URL and the production URL (both set by Vercel), and ALLOWED_ORIGINS."""
    out = set(LOCAL_ORIGINS)
    for name in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
        if env.get(name):
            out.add("https://" + env[name])
    out |= {o.strip().rstrip("/") for o in env.get("ALLOWED_ORIGINS", "").split(",") if o.strip()}
    return out


def cors_headers(origin: str | None, env=os.environ) -> dict:
    if not origin or origin not in allowed_origins(env):
        return {}
    return {"Access-Control-Allow-Origin": origin, "Vary": "Origin",
            "Access-Control-Allow-Methods": "POST, OPTIONS", "Access-Control-Allow-Headers": "Content-Type"}


def _header(headers, name: str):
    """Header lookup that works on a dict (tests) and on http.server's headers (any case)."""
    if hasattr(headers, "get_all"):
        return headers.get(name)
    return next((v for k, v in headers.items() if k.lower() == name.lower()), None)


def handle(path: str, headers, read, ip: str, answer, voice_turn, limiter=LIMITER, now=None, env=os.environ):
    """One POST. `read(n)` returns at most n body bytes; `answer` and `voice_turn` are the chatbot's.
    Returns (status, payload, extra_headers). Never raises: every problem is a status and a message."""
    now = time.time() if now is None else now
    origin = _header(headers, "Origin")
    extra = cors_headers(origin, env)
    if path not in ROUTES:
        return 404, {"error": "not found"}, extra
    if origin is not None and origin not in allowed_origins(env):
        return 403, {"error": "requests are accepted only from this site's own pages"}, {}
    if not limiter.allow(ip, now):
        return 429, {"error": f"too many questions from your address; the limit is {RATE} questions a minute"}, extra
    try:
        length = int(_header(headers, "Content-Length") or 0)
    except ValueError:
        return 400, {"error": "bad Content-Length"}, extra
    try:
        if path == "/api/voice":
            if length > MAX_AUDIO_BYTES:
                return 413, {"error": f"recording too large ({length} bytes); the limit is {MAX_AUDIO_BYTES} bytes"}, extra
            ctype = (_header(headers, "Content-Type") or "").split(";")[0].strip()
            fmt = FORMATS.get(ctype)
            if not fmt:
                return 415, {"error": f"unsupported audio type {ctype!r}; send one of {sorted(FORMATS)}"}, extra
            if length == 0:
                return 400, {"error": "the recording is empty"}, extra
            return 200, voice_turn(read(length), fmt), extra
        if length > MAX_QUESTION_CHARS * 4:          # 4 bytes is the most one character takes in UTF-8
            return 413, {"error": f"question too long ({length} bytes); the limit is {MAX_QUESTION_CHARS} characters"}, extra
        question = read(length).decode("utf-8", errors="replace").strip()
        if not question:
            return 400, {"error": "send the question as the request body"}, extra
        if len(question) > MAX_QUESTION_CHARS:
            return 413, {"error": f"question too long ({len(question)} characters); the limit is {MAX_QUESTION_CHARS}"}, extra
        reply, cost, trace = answer(question)
        return 200, {"transcript": question, "answer": reply, "audio_b64": None,
                     "cost": {"stt": 0, "chat": cost, "tts": 0}, "trace": trace}, extra
    except Exception as e:  # noqa: BLE001  (the provider's message goes back, never the key)
        msg = str(e)
        if "key limit" in msg.lower() or "insufficient credits" in msg.lower():
            return 503, {"error": BUDGET_MESSAGE}, extra
        return 502, {"error": msg[:500]}, extra


def client_ip(handler, env=os.environ) -> str:
    """The visitor's address: the host's header on Vercel, the socket's address locally (where any
    header is one the client wrote, so it could dodge the limit)."""
    if env.get("VERCEL"):
        for name in ("x-real-ip", "x-forwarded-for"):
            value = handler.headers.get(name)
            if value:
                return value.split(",")[0].strip()
    return handler.client_address[0]


def send(handler, status: int, payload: dict, extra: dict | None = None) -> None:
    body = json.dumps(payload).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    for k, v in (extra or {}).items():
        handler.send_header(k, v)
    handler.end_headers()
    handler.wfile.write(body)


def serve_post(handler, path: str, answer, voice_turn) -> None:
    """The adapter both servers use: a BaseHTTPRequestHandler in, a JSON reply out."""
    status, payload, extra = handle(path, handler.headers, handler.rfile.read, client_ip(handler), answer, voice_turn)
    send(handler, status, payload, extra)


def serve_options(handler) -> None:
    handler.send_response(204 if cors_headers(handler.headers.get("Origin")) else 403)
    for k, v in cors_headers(handler.headers.get("Origin")).items():
        handler.send_header(k, v)
    handler.end_headers()
