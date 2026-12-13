"""The local server: the same page and routes as the deployed site, on localhost.

    export OPENROUTER_API_KEY=...
    python voice/server.py           # then open http://localhost:8000

GET  /            the page (public/index.html, the same file the host serves).
POST /api/voice   body = audio bytes; header Content-Type says which format. Transcription, the
                  chatbot's answer, speech: three billed calls on the server, none in the browser.
POST /api/ask     body = the question as text; the same answer without the transcription step.

The chatbot itself is voice/chatbot.py; the route cap (length, size, origin, rate) is voice/caps.py.
Both are shared with the deployed functions in api/, so localhost refuses what the site refuses.
"""
import os
import pathlib
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import caps
import chatbot

KEY = os.environ["OPENROUTER_API_KEY"]                       # fail fast at startup; never sent to the browser
PAGE = (pathlib.Path(__file__).resolve().parents[1] / "public" / "index.html").read_bytes()
SYSTEM = chatbot.SYSTEM                                      # the evals import these two from here
client = chatbot.get_client()
answer, voice_turn = chatbot.answer, chatbot.voice_turn


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/api/"):
            return caps.send(self, 405, {"error": "POST only"})
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(PAGE)

    def do_POST(self):
        caps.serve_post(self, self.path, chatbot.answer, chatbot.voice_turn)

    def do_OPTIONS(self):
        caps.serve_options(self)


if __name__ == "__main__":
    print(f"http://localhost:8000  (stt {chatbot.STT_MODEL}, chat {chatbot.CHAT_MODEL}, "
          f"tts {chatbot.TTS_MODEL}/{chatbot.TTS_VOICE})")
    try:
        ThreadingHTTPServer(("localhost", 8000), Handler).serve_forever()    # a slow turn must not block the next visitor
    except KeyboardInterrupt:
        print("\nstopped")
