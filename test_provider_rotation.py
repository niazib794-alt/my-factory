"""Phase D: provider rotation and fallback, with simulated provider replies (no network, no live keys)."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("GRIPCO_DATA", tempfile.mkdtemp())
import engine  # noqa: E402


class Resp:
    def __init__(self, status, payload=None, text=""):
        self.status_code = status
        self._payload = payload
        self.text = text or (json.dumps(payload) if payload is not None else "error body")

    def json(self):
        return self._payload


def gemini_ok(text="ok"):
    return Resp(200, {"candidates": [{"content": {"parts": [{"text": text}]}}]})


def openai_ok(text="ok"):
    return Resp(200, {"choices": [{"message": {"content": text}}]})


def entries():
    base = [{"name": "Gemini 1", "kind": "gemini", "key": "g1", "model": "m", "base": "", "duties": ["Research"], "on": True},
            {"name": "Groq 1", "kind": "openai", "key": "q1", "model": "m", "base": "https://api.groq.com/openai/v1", "duties": ["Research"], "on": True},
            {"name": "Groq 2", "kind": "openai", "key": "q2", "model": "m", "base": "https://api.groq.com/openai/v1", "duties": ["Research"], "on": True}]
    return base


class Rotation(unittest.TestCase):
    def setUp(self):
        engine.DEAD.clear()

    def tearDown(self):
        engine.DEAD.clear()

    def run_with(self, responses, ents=None):
        """responses: a function of URL -> Resp, or a list consumed in order."""
        calls = []

        def fake_post(url, headers=None, json=None, timeout=None):
            calls.append(url)
            return responses(url) if callable(responses) else responses.pop(0)
        with mock.patch("engine.requests.post", side_effect=fake_post), mock.patch("engine.time.sleep"):
            out = engine.run_job("Research", "sys", "user", ents or entries(), [], ["k"])
        return out, calls

    def test_rate_limited_key_is_retried_then_next_provider_answers(self):
        def responder(url):
            if "generativelanguage" in url or "gemini" in url.lower():
                return Resp(429, text="rate limited")
            return openai_ok("answer from groq")
        (text, slot), calls = self.run_with(responder)
        self.assertEqual(slot, "Groq 1")
        self.assertIn("answer from groq", text)
        self.assertNotIn("Gemini 1", engine.DEAD, "a rate limit must not switch the key off for good")

    def test_refused_key_is_switched_off_and_skipped_next_time(self):
        def responder(url):
            return Resp(401, text="invalid key") if "groq" in url and not calls_seen else openai_ok("ok")
        calls_seen = []
        with mock.patch("engine.requests.post", side_effect=lambda url, headers=None, json=None, timeout=None:
                        (calls_seen.append(url) or (Resp(401, text="invalid key") if "api.groq.com" in url and headers.get("Authorization") == "Bearer q1" else
                                                    (gemini_ok("gem") if "generativelanguage" in url else openai_ok("ok"))))), \
                mock.patch("engine.time.sleep"):
            ents = [{"name": "Groq 1", "kind": "openai", "key": "q1", "model": "m", "base": "https://api.groq.com/openai/v1", "duties": ["Research"], "on": True},
                    {"name": "Groq 2", "kind": "openai", "key": "q2", "model": "m", "base": "https://api.groq.com/openai/v1", "duties": ["Research"], "on": True}]
            _, s1 = engine.run_job("Research", "sys", "user", ents, [], ["k"])
            n_before = len(calls_seen)
            _, s2 = engine.run_job("Research", "sys", "user", ents, [], ["k"])
            used_again = [c for c in calls_seen[n_before:] if "api.groq.com" in c]
        self.assertEqual(s1, "Groq 2")
        self.assertIn("Groq 1", engine.DEAD)
        self.assertEqual(s2, "Groq 2")
        self.assertEqual(len(used_again), 1, "the refused key must not be called again")

    def test_server_error_then_recovery_inside_one_provider(self):
        seq = [Resp(500, text="busy"), Resp(503, text="busy"), openai_ok("recovered")]
        with mock.patch("engine.requests.post", side_effect=lambda *a, **k: seq.pop(0)), mock.patch("engine.time.sleep"):
            text = engine._post("https://x.example/v1/chat/completions", {}, {}, timeout=5)
        self.assertEqual(text["choices"][0]["message"]["content"], "recovered")

    def test_timeout_moves_to_the_next_provider(self):
        import requests

        def responder(url):
            if "generativelanguage" in url:
                raise requests.exceptions.Timeout("slow network")
            return openai_ok("after timeout")
        with mock.patch("engine.requests.post", side_effect=lambda url, headers=None, json=None, timeout=None: responder(url)), \
                mock.patch("engine.time.sleep"):
            ents = entries()
            text, slot = engine.run_job("Research", "sys", "user", ents, [], ["k"])
        self.assertEqual(slot, "Groq 1")
        self.assertIn("after timeout", text)

    def test_every_provider_failing_gives_one_clear_error(self):
        with mock.patch("engine.requests.post", side_effect=lambda *a, **k: Resp(500, text="down")), mock.patch("engine.time.sleep"):
            with self.assertRaises(engine.EngineError) as cm:
                engine.run_job("Research", "sys", "user", entries(), [], ["k"])
        self.assertTrue(str(cm.exception))


class KeyDiscovery(unittest.TestCase):
    def test_three_gemini_keys(self):
        out, _tavily = engine.assign_keys({"GEMINI_KEY_1": "a", "GEMINI_KEY_2": "b", "GEMINI_KEY_3": "c"})
        self.assertEqual([out["gem1"], out["gem2"], out["gem3"]], ["a", "b", "c"])

    def test_two_groq_keys_and_one_openrouter_key(self):
        out, _tavily = engine.assign_keys({"GROQ_KEY": "g1", "GROQ_KEY_2": "g2", "OPENROUTER_KEY": "o1"})
        self.assertEqual(out["groq"], "g1")
        self.assertEqual(out["groq2"], "g2")
        self.assertEqual(out["openrouter"], "o1")

    def test_cohere_tavily_and_mistral_keys(self):
        out, _tavily = engine.assign_keys({"COHERE_KEY": "c1", "MISTRAL_KEY": "m1"})
        self.assertEqual(out["cohere"], "c1")
        self.assertEqual(out["mistral"], "m1")
        self.assertIn("mistral", {s["id"] for s in engine.SLOT_DEFS})

    def test_mistral_model_and_base_are_set(self):
        slot = next(s for s in engine.SLOT_DEFS if s["id"] == "mistral")
        self.assertEqual(slot["base"], "https://api.mistral.ai/v1")
        self.assertEqual(engine.MODEL_DEFAULT["mistral"], "mistral-small-latest")


if __name__ == "__main__":
    unittest.main(verbosity=2)
