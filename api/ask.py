"""Vercel function served at /api/ask: the typed question. The key is read from the host's secret
store (OPENROUTER_API_KEY) on the server; the browser never sees it. Same cap and same chatbot as
the local server (voice/caps.py, voice/chatbot.py)."""
import pathlib
import sys
from http.server import BaseHTTPRequestHandler

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "voice")]
import caps
import chatbot


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        caps.serve_post(self, "/api/ask", chatbot.answer, chatbot.voice_turn)

    def do_OPTIONS(self):
        caps.serve_options(self)

    def do_GET(self):
        caps.send(self, 405, {"error": "POST only"})
