"""No-key tests of the route caps (spec "November 30: hosting", behavior 34). No model, no network.

    python -m pytest voice/tests/test_caps.py -v

Every refused request is checked twice: it gets its status and message, and the fake chatbot's
counter shows that no model call was made. They prove what our code does with a request; they
prove nothing about Vercel's own limits or its WAF rule.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from caps import (
    MAX_AUDIO_BYTES,
    MAX_QUESTION_CHARS,
    RateLimiter,
    allowed_origins,
    client_ip,
    cors_headers,
    handle,
)

ENV = {"VERCEL_URL": "portfolio-abc123.vercel.app", "VERCEL_PROJECT_PRODUCTION_URL": "javier-romo.vercel.app"}
SITE = "https://javier-romo.vercel.app"


class FakeBot:
    """Stands in for chatbot.answer and chatbot.voice_turn; counts calls, never calls a model."""

    def __init__(self, error=None):
        self.asked, self.heard, self.error = [], [], error

    def answer(self, question):
        self.asked.append(question)
        if self.error:
            raise self.error
        return "Javier has shipped Java projects.", 0.0002, {"stopped_by": "answer"}

    def voice_turn(self, audio, fmt):
        self.heard.append((len(audio), fmt))
        return {"transcript": "hi", "answer": "hello", "audio_b64": None}


def call(path="/api/ask", body=b"Does Javier know Java?", origin=SITE, ctype="text/plain", ip="1.2.3.4",
         bot=None, limiter=None, now=1000.0, length=None):
    bot = bot or FakeBot()
    headers = {"Content-Type": ctype, "Content-Length": str(len(body) if length is None else length)}
    if origin is not None:
        headers["Origin"] = origin
    status, payload, extra = handle(path, headers, lambda n: body[:n], ip, bot.answer, bot.voice_turn,
                                    limiter=limiter or RateLimiter(), now=now, env=ENV)
    return status, payload, extra, bot


def test_a_question_from_the_site_is_answered():
    status, payload, extra, bot = call()
    assert status == 200
    assert payload["answer"] == "Javier has shipped Java projects."
    assert bot.asked == ["Does Javier know Java?"]
    assert extra["Access-Control-Allow-Origin"] == SITE


def test_a_question_with_no_origin_header_is_answered():
    """curl sends no Origin. CORS is not authentication; the rate limit and the key's credit limit are."""
    status, _, extra, bot = call(origin=None)
    assert status == 200 and len(bot.asked) == 1
    assert "Access-Control-Allow-Origin" not in extra


def test_a_question_of_exactly_the_limit_is_answered():
    status, _, _, bot = call(body=b"a" * MAX_QUESTION_CHARS)
    assert status == 200 and len(bot.asked) == 1


def test_a_question_one_character_too_long_gets_413_and_no_model_call():
    status, payload, _, bot = call(body=b"a" * (MAX_QUESTION_CHARS + 1))
    assert status == 413
    assert payload["error"] == f"question too long ({MAX_QUESTION_CHARS + 1} characters); the limit is {MAX_QUESTION_CHARS}"
    assert bot.asked == []


def test_a_huge_typed_body_is_refused_before_it_is_read():
    read = []
    headers = {"Origin": SITE, "Content-Length": "50000000"}
    status, payload, _ = handle("/api/ask", headers, lambda n: read.append(n) or b"", "1.2.3.4",
                                FakeBot().answer, FakeBot().voice_turn, limiter=RateLimiter(), now=0, env=ENV)
    assert status == 413 and read == []
    assert payload["error"] == f"question too long (50000000 bytes); the limit is {MAX_QUESTION_CHARS} characters"


def test_an_empty_question_gets_400_and_no_model_call():
    status, _, _, bot = call(body=b"   ")
    assert status == 400 and bot.asked == []


def test_audio_over_the_cap_gets_413_and_no_model_call():
    status, payload, _, bot = call(path="/api/voice", body=b"", ctype="audio/webm", length=MAX_AUDIO_BYTES + 1)
    assert status == 413
    assert "limit is 4000000 bytes" in payload["error"]
    assert bot.heard == []


def test_audio_under_the_cap_is_sent_on():
    status, _, _, bot = call(path="/api/voice", body=b"\x1a\x45\xdf\xa3" * 10, ctype="audio/webm")
    assert status == 200 and bot.heard == [(40, "webm")]


def test_an_unknown_audio_type_gets_415_and_no_model_call():
    status, _, _, bot = call(path="/api/voice", body=b"xx", ctype="video/avi")
    assert status == 415 and bot.heard == []


def test_a_foreign_origin_gets_403_and_no_model_call():
    status, payload, extra, bot = call(origin="https://evil.example")
    assert status == 403
    assert payload["error"] == "requests are accepted only from this site's own pages"
    assert bot.asked == []
    assert "Access-Control-Allow-Origin" not in extra


def test_the_deployment_url_and_localhost_are_allowed_origins():
    allowed = allowed_origins(ENV)
    assert {"https://portfolio-abc123.vercel.app", SITE, "http://localhost:8000"} <= allowed
    assert "https://evil.example" not in allowed
    assert allowed_origins({"ALLOWED_ORIGINS": "https://a.example, https://b.example"}) >= {
        "https://a.example", "https://b.example"}


def test_the_eleventh_request_in_a_minute_from_one_ip_gets_429_and_no_model_call():
    limiter, bot = RateLimiter(), FakeBot()
    for i in range(10):
        assert call(limiter=limiter, bot=bot, now=1000.0 + i)[0] == 200
    status, payload, _, _ = call(limiter=limiter, bot=bot, now=1010.0)
    assert status == 429
    assert "10 questions a minute" in payload["error"]
    assert len(bot.asked) == 10


def test_another_ip_and_the_next_minute_are_not_limited():
    limiter = RateLimiter()
    for i in range(10):
        call(limiter=limiter, now=1000.0 + i)
    assert call(limiter=limiter, ip="5.6.7.8", now=1010.0)[0] == 200
    assert call(limiter=limiter, now=1061.0)[0] == 200


def test_an_unknown_path_is_404():
    assert call(path="/api/admin")[0] == 404


def test_a_used_up_key_becomes_a_plain_503_without_the_provider_text():
    bot = FakeBot(error=RuntimeError("403 Key limit exceeded (total limit). Manage it using https://openrouter.ai/settings/keys"))
    status, payload, _, _ = call(bot=bot)
    assert status == 503
    assert payload["error"] == "this site's question budget is used up for now"


def test_any_other_provider_error_is_a_502_with_its_message():
    status, payload, _, _ = call(bot=FakeBot(error=RuntimeError("upstream timeout")))
    assert status == 502 and payload["error"] == "upstream timeout"


def test_cors_headers_only_for_an_allowed_origin():
    assert cors_headers(SITE, ENV)["Access-Control-Allow-Origin"] == SITE
    assert cors_headers("https://evil.example", ENV) == {}
    assert cors_headers(None, ENV) == {}


def test_an_empty_recording_gets_400_and_no_model_call():
    """An accidental tap sends no audio; transcribing nothing would still be a billed call."""
    status, _, _, bot = call(path="/api/voice", body=b"", ctype="audio/webm")
    assert status == 400 and bot.heard == []


class FakeHandler:
    def __init__(self, headers, address="9.9.9.9"):
        self.headers, self.client_address = headers, (address, 5000)


def test_locally_the_socket_address_is_used_not_a_header_the_client_sets():
    h = FakeHandler({"x-forwarded-for": "1.1.1.1"})
    assert client_ip(h, env={}) == "9.9.9.9"


def test_on_vercel_the_hosts_header_is_used():
    h = FakeHandler({"x-real-ip": "5.6.7.8", "x-forwarded-for": "1.1.1.1"})
    assert client_ip(h, env={"VERCEL": "1"}) == "5.6.7.8"


def test_the_limiter_forgets_an_address_once_its_window_is_empty():
    limiter = RateLimiter()
    assert limiter.allow("1.2.3.4", now=0.0)
    assert limiter.allow("5.6.7.8", now=1000.0)
    assert "1.2.3.4" not in limiter.hits
