"""Vercel function served at /api/voice: a recording in, the transcript, the answer and the spoken
answer out. One transcription, the chatbot's answer, one speech call, all on the server with the key
from the host's secret store. Same cap and same chatbot as the local server."""
import pathlib
import sys
from http.server import BaseHTTPRequestHandler

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "voice")]
import caps
import chatbot


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        caps.serve_post(self, "/api/voice", chatbot.answer, chatbot.voice_turn)

    def do_OPTIONS(self):
        caps.serve_options(self)

    def do_GET(self):
        caps.send(self, 405, {"error": "POST only"})
