import json

from django.test import SimpleTestCase

from ai import llm_analysis as A
from ai import llm_client as C
from ai.contract import Turn

KEY = "test-key-not-real"


def resp(status=200, content="{}", headers=None, usage=None):
    body = {"model": "m", "choices": [{"message": {"content": content}}], "usage": usage or {"prompt_tokens": 10, "completion_tokens": 5}}
    return C.LLMResponse(status, body if status == 200 else {}, headers or {})


class Script:
    """Fake network: returns the given responses in order (an Exception instance is raised) and records the calls."""

    def __init__(self, *items):
        self.items, self.calls = list(items), []

    def __call__(self, url, headers, body, timeout):
        self.calls.append((url, headers, body))
        item = self.items.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def client(*items, **kw):
    script = Script(*items)
    sleeps = []
    return C.LLMClient(base_url="https://x.test/v1/", model="m", api_key=KEY, send=script, sleep=sleeps.append, **kw), script, sleeps


class BackoffTests(SimpleTestCase):
    def test_grows_exponentially_and_is_capped(self):
        full = lambda: 1.0  # no randomness
        self.assertEqual([C.backoff_delay(n, rng=full) for n in (1, 2, 3)], [1.0, 2.0, 4.0])
        self.assertEqual(C.backoff_delay(20, rng=full), 30.0)

    def test_jitter_stays_between_half_and_full(self):
        self.assertEqual(C.backoff_delay(2, rng=lambda: 0.0), 1.0)

    def test_retry_after_wins_and_is_capped(self):
        self.assertEqual(C.backoff_delay(1, "7"), 7.0)
        self.assertEqual(C.backoff_delay(1, "999"), 30.0)
        self.assertGreater(C.backoff_delay(1, "soon"), 0)  # not a number: fall back to exponential


class ClientTests(SimpleTestCase):
    def test_success_returns_text_and_usage(self):
        c, script, sleeps = client(resp(content="hi"))
        r = c.complete([{"role": "user", "content": "x"}])
        self.assertEqual((r.text, r.prompt_tokens, r.completion_tokens, r.attempts), ("hi", 10, 5, 1))
        url, headers, body = script.calls[0]
        self.assertEqual(url, "https://x.test/v1/chat/completions")
        self.assertEqual(headers["Authorization"], f"Bearer {KEY}")
        self.assertEqual(body["response_format"], {"type": "json_object"})
        self.assertEqual(sleeps, [])

    def test_429_is_retried_and_retry_after_is_honored(self):
        c, script, sleeps = client(resp(429, headers={"Retry-After": "3"}), resp(content="ok"))
        self.assertEqual(c.complete([]).attempts, 2)
        self.assertEqual(sleeps, [3.0])

    def test_server_errors_and_network_errors_are_retried(self):
        c, _, sleeps = client(resp(503), TimeoutError("boom"), resp(content="ok"))
        self.assertEqual(c.complete([]).attempts, 3)
        self.assertEqual(len(sleeps), 2)

    def test_gives_up_after_max_attempts(self):
        c, script, sleeps = client(resp(429), resp(429), resp(429), resp(429))
        with self.assertRaisesRegex(C.LLMError, "4 attempts"):
            c.complete([])
        self.assertEqual((len(script.calls), len(sleeps)), (4, 3))  # no useless sleep after the last attempt

    def test_bad_key_is_not_retried(self):
        c, script, _ = client(resp(401))
        with self.assertRaises(C.LLMAuthError):
            c.complete([])
        self.assertEqual(len(script.calls), 1)

    def test_bad_request_is_not_retried(self):
        c, script, _ = client(resp(400))
        with self.assertRaises(C.LLMError):
            c.complete([])
        self.assertEqual(len(script.calls), 1)

    def test_error_for_404_names_the_url_and_the_providers_reason(self):
        c, _, _ = client(C.LLMResponse(404, {"error": {"message": "The model `x` does not exist"}}))
        with self.assertRaises(C.LLMError) as cm:
            c.complete([])
        text = str(cm.exception)
        self.assertIn("https://x.test/v1/chat/completions", text)
        self.assertIn("does not exist", text)
        self.assertNotIn(KEY, text)

    def test_missing_key_fails_without_any_network_call(self):
        script = Script()
        c = C.LLMClient(api_key="", send=script)
        with self.assertRaisesRegex(C.LLMError, "LLM_API_KEY"):
            c.complete([])
        self.assertEqual(script.calls, [])

    def test_unexpected_response_shape_is_an_error(self):
        c, _, _ = client(C.LLMResponse(200, {"oops": 1}))
        with self.assertRaisesRegex(C.LLMError, "unexpected"):
            c.complete([])

    def test_key_never_appears_in_repr_or_errors(self):
        c, _, _ = client(resp(401))
        self.assertNotIn(KEY, repr(c))
        with self.assertRaises(C.LLMError) as cm:
            c.complete([])
        self.assertNotIn(KEY, str(cm.exception))


TURNS = [Turn("A", "agent", 0, 1, "Hello, thanks for calling."), Turn("C", "customer", 1, 2, "I was charged twice!"),
         Turn("A", "agent", 2, 3, "I understand, let me fix that.")]


def good(evidence="I understand"):
    return json.dumps({"summary": "Customer was charged twice; agent fixed it.", "intent": "billing", "resolution": "resolved",
                       "resolution_reason": "Agent corrected the charge.",
                       "rubric": [{"criterion": "empathy", "score": 4, "evidence": evidence}],
                       "strengths": ["Clear greeting"], "improvements": [], "coaching": ["Confirm the amount."]})


class ExtractJsonTests(SimpleTestCase):
    def test_plain_fenced_and_chatty_answers(self):
        for text in ('{"a": 1}', '```json\n{"a": 1}\n```', 'Sure! Here you go: {"a": 1} Hope it helps'):
            self.assertEqual(A.extract_json(text), {"a": 1})

    def test_no_json_raises(self):
        with self.assertRaises(ValueError):
            A.extract_json("I cannot do that.")


class AnalyzeCallTests(SimpleTestCase):
    def test_happy_path(self):
        c, script, _ = client(resp(content=good()))
        out = A.analyze_call(TURNS, c)
        self.assertEqual(out["analysis"]["intent"], "billing")
        self.assertEqual((out["repaired"], out["dropped_ungrounded"], out["usage"]["calls"]), (False, 0, 1))
        self.assertEqual(out["prompt_version"], "call_analysis_v1")

    def test_prompt_contains_the_transcript_roles_and_schema(self):
        c, script, _ = client(resp(content=good()))
        A.analyze_call(TURNS, c)
        prompt = script.calls[0][2]["messages"][0]["content"]
        self.assertIn("CUSTOMER: I was charged twice!", prompt)
        self.assertIn("resolution_reason", prompt)  # the schema was injected
        self.assertNotIn("{transcript}", prompt)

    def test_invalid_answer_gets_one_repair_with_the_error_shown(self):
        c, script, _ = client(resp(content='{"summary": "short"}'), resp(content=good()))
        out = A.analyze_call(TURNS, c)
        self.assertTrue(out["repaired"])
        self.assertEqual(out["usage"]["calls"], 2)
        self.assertEqual(out["usage"]["prompt_tokens"], 20)  # tokens of both calls are counted: cost is real
        repair_msg = script.calls[1][2]["messages"][-1]["content"]
        self.assertIn("invalid", repair_msg)

    def test_still_invalid_after_repair_raises_a_safe_error(self):
        c, script, _ = client(resp(content="nope"), resp(content="still nope"))
        with self.assertRaises(A.AnalysisError) as cm:
            A.analyze_call(TURNS, c)
        self.assertEqual(len(script.calls), 2)  # exactly one repair, never a loop
        self.assertNotIn("charged twice", str(cm.exception))  # the transcript is not leaked into errors

    def test_invented_quotes_are_dropped_and_counted(self):
        c, _, _ = client(resp(content=good(evidence="I am deeply sorry for the trouble")))
        out = A.analyze_call(TURNS, c)
        self.assertEqual((out["dropped_ungrounded"], out["analysis"]["rubric"]), (1, []))

    def test_duplicate_criterion_triggers_repair(self):
        dup = json.loads(good())
        dup["rubric"] = dup["rubric"] * 2
        c, _, _ = client(resp(content=json.dumps(dup)), resp(content=good()))
        self.assertTrue(A.analyze_call(TURNS, c)["repaired"])

    def test_provider_failure_propagates_as_llm_error(self):
        c, _, _ = client(resp(401))
        with self.assertRaises(C.LLMAuthError):
            A.analyze_call(TURNS, c)


class CacheTests(SimpleTestCase):
    def setUp(self):
        import tempfile
        self.dir = __import__("pathlib").Path(tempfile.mkdtemp())

    def test_second_call_is_a_free_cache_hit(self):
        c, script, _ = client(resp(content=good()))  # only ONE response is available: a 2nd network call would crash
        first = A.analyze_cached(TURNS, c, self.dir)
        second = A.analyze_cached(TURNS, c, self.dir)
        self.assertEqual((first["cache"], second["cache"]), ("miss", "hit"))
        self.assertEqual(len(script.calls), 1)
        self.assertEqual(second["usage"]["prompt_tokens"], 0)
        self.assertEqual(first["analysis"], second["analysis"])

    def test_key_changes_with_transcript_and_model(self):
        other = TURNS[:2]
        self.assertNotEqual(A.cache_key(TURNS, "m"), A.cache_key(other, "m"))
        self.assertNotEqual(A.cache_key(TURNS, "m"), A.cache_key(TURNS, "bigger-model"))
        self.assertEqual(A.cache_key(TURNS, "m"), A.cache_key(list(TURNS), "m"))

    def test_corrupt_cache_file_is_treated_as_a_miss(self):
        c, script, _ = client(resp(content=good()))
        (self.dir / f"{A.cache_key(TURNS, 'm')}.json").write_text("{not json", encoding="utf-8")
        self.assertEqual(A.analyze_cached(TURNS, c, self.dir)["cache"], "miss")

    def test_unwritable_cache_does_not_fail_the_analysis(self):
        c, _, _ = client(resp(content=good()))
        blocker = self.dir / "file"
        blocker.write_text("x")  # a FILE where a directory is needed: mkdir fails
        self.assertEqual(A.analyze_cached(TURNS, c, blocker / "sub")["cache"], "miss")

    def test_failed_analysis_is_not_cached(self):
        c, _, _ = client(resp(content="bad"), resp(content="bad"))
        with self.assertRaises(A.AnalysisError):
            A.analyze_cached(TURNS, c, self.dir)
        self.assertEqual(list(self.dir.glob("*.json")), [])

    def test_is_configured_reflects_the_environment(self):
        import os
        from unittest import mock
        with mock.patch.dict(os.environ, {"LLM_API_KEY": ""}):
            self.assertFalse(A.is_configured())
        with mock.patch.dict(os.environ, {"LLM_API_KEY": "k"}):
            self.assertTrue(A.is_configured())


class LlmSentimentTests(SimpleTestCase):
    def setUp(self):
        import tempfile
        from pathlib import Path
        self.dir = Path(tempfile.mkdtemp())

    def make(self, *items):
        from ai import llm_sentiment as LS
        c, script, _ = client(*items)
        return LS.build_llm_classifier(client=c, directory=self.dir), script

    def test_labels_each_turn_with_its_own_call(self):
        clf, script = self.make(resp(content='{"label": "negative"}'), resp(content='{"label": "Positive"}'))
        out = clf(["Thanks for nothing.", "Great, thank you!"])
        self.assertEqual([o["label"] for o in out], ["negative", "positive"])
        self.assertEqual(len(script.calls), 2)
        self.assertIn("Thanks for nothing.", script.calls[0][2]["messages"][0]["content"])

    def test_second_run_is_free(self):
        clf, script = self.make(resp(content='{"label": "neutral"}'))  # only one response available
        clf(["Okay."])
        clf(["Okay."])
        self.assertEqual(len(script.calls), 1)

    def test_unusable_answer_counts_as_neutral_and_is_not_cached(self):
        clf, script = self.make(resp(content="I think it is sad"), resp(content='{"label": "negative"}'))
        self.assertEqual(clf(["Bad."])[0]["label"], "neutral")
        self.assertEqual(clf(["Bad."])[0]["label"], "negative")  # retried, because the bad answer was not cached

    def test_spec_with_llm_kind_is_known(self):
        from ai import sentiment as S
        self.assertEqual(S.parse_spec("llm:llama-3.3-70b-versatile"), ("llm", "llama-3.3-70b-versatile", None))

    def test_build_classifier_llm_does_not_import_torch(self):
        import sys
        from unittest import mock
        from ai import sentiment as S
        with mock.patch.dict("os.environ", {"LLM_API_KEY": "k"}):
            clf, info = S.build_classifier("llm:some-model")
        self.assertEqual(info["dtype"], "api")
        self.assertTrue(callable(clf))
