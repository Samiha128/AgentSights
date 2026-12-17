import json
import os
import tempfile
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase

from ai import report_summary as RS
from ai import reporting as R
from ai import scoring as S
from ai.llm_client import LLMClient, LLMError, LLMResponse


def item(criterion, score):
    return {"criterion": criterion, "score": score, "evidence": "x y z"}


SENT = {"overall": "neutral", "score": 0.0, "trajectory": "stable"}


class SkillScoreTests(SimpleTestCase):
    def test_maps_criteria_to_dashboard_skills_on_0_100(self):
        r = [item("empathy", 4), item("greeting", 5), item("closing", 3), item("problem_understanding", 2), item("solution_clarity", 4)]
        self.assertEqual(S.skill_scores(r), {"Empathy": 80, "Professionalism": 80, "Problem Solving": 60})

    def test_a_skill_without_evidence_is_left_out_not_guessed(self):
        self.assertEqual(S.skill_scores([item("empathy", 5)]), {"Empathy": 100})
        self.assertEqual(S.skill_scores([]), {})

    def test_every_rubric_criterion_feeds_a_skill(self):
        from ai.llm_schema import CRITERIA
        mapped = {c for cs in S.SKILLS.values() for c in cs}
        self.assertEqual(mapped, set(CRITERIA))


class QualityScoreTests(SimpleTestCase):
    def test_weights_add_up_to_one(self):
        self.assertAlmostEqual(sum(S.QUALITY_WEIGHTS.values()), 1.0)

    def test_blend_of_behavioral_and_rubric(self):
        q = S.quality_score(80.0, [item("empathy", 4)])  # rubric 4 -> 80
        self.assertEqual(q["score"], 80.0)
        q = S.quality_score(60.0, [item("empathy", 5)])  # (60 + 100) / 2
        self.assertEqual(q["score"], 80.0)
        self.assertEqual([c["name"] for c in q["components"]], ["behavioral", "rubric"])

    def test_missing_source_is_renormalised_and_visible(self):
        q = S.quality_score(70.0, [])
        self.assertEqual((q["score"], q["components"][0]["weight"]), (70.0, 1.0))
        q = S.quality_score(0.0, [item("empathy", 3)])  # behavioural 0.0 = "not computed"
        self.assertEqual((q["score"], [c["name"] for c in q["components"]]), (60.0, ["rubric"]))

    def test_nothing_available_gives_none(self):
        self.assertEqual(S.quality_score(None, [])["score"], None)


class CsatTests(SimpleTestCase):
    def test_neutral_call_is_the_base(self):
        self.assertEqual(S.estimate_csat(SENT)["score"], 3.0)

    def test_happy_resolved_call_is_high_and_capped_at_5(self):
        happy = {"overall": "positive", "score": 0.9, "trajectory": "improved"}
        out = S.estimate_csat(happy, "resolved", [item("empathy", 5)])
        self.assertEqual(out["score"], 5.0)

    def test_angry_unresolved_call_is_low_and_floored_at_1(self):
        angry = {"overall": "negative", "score": -0.95, "trajectory": "worsened"}
        out = S.estimate_csat(angry, "unresolved", [item("empathy", 1)])
        self.assertEqual(out["score"], 1.0)

    def test_each_signal_moves_the_score_in_the_right_direction(self):
        base = S.estimate_csat(SENT, "unclear", [item("empathy", 3)])["score"]
        self.assertGreater(S.estimate_csat(SENT, "resolved", [item("empathy", 3)])["score"], base)
        self.assertLess(S.estimate_csat(SENT, "unresolved", [item("empathy", 3)])["score"], base)
        self.assertGreater(S.estimate_csat({**SENT, "score": 0.5}, "unclear", [item("empathy", 3)])["score"], base)
        self.assertLess(S.estimate_csat(SENT, "unclear", [item("empathy", 1)])["score"], base)

    def test_components_explain_the_total(self):
        out = S.estimate_csat({"overall": "positive", "score": 0.4, "trajectory": "improved"}, "resolved", [item("empathy", 5)])
        self.assertEqual(round(sum(c["effect"] for c in out["components"]), 1), out["score"])
        self.assertEqual(out["label"], "Estimated CSAT")  # honest name: it is an estimate, not a trained model

    def test_no_customer_sentiment_means_no_csat(self):
        self.assertIsNone(S.estimate_csat(None)["score"])
        self.assertIsNone(S.estimate_csat({"overall": "unknown", "score": 0.0})["score"])


class ScoreCallTests(SimpleTestCase):
    def test_full_stages(self):
        stages = {"behavioral": {"analysis": {"behavioral_score": 80.0}}, "sentiment": {"summary": SENT},
                  "llm": {"analysis": {"resolution": "resolved", "rubric": [item("empathy", 4)]}}}
        out = S.score_call(stages)
        self.assertEqual(out["quality"]["score"], 80.0)
        self.assertEqual(out["skills"], {"Empathy": 80})
        self.assertEqual(out["sources"], {"behavioral": True, "sentiment": True, "llm": True})

    def test_without_llm_it_still_works(self):
        out = S.score_call({"behavioral": {"analysis": {"behavioral_score": 72.0}}, "sentiment": {"summary": SENT}})
        self.assertEqual((out["quality"]["score"], out["skills"], out["sources"]["llm"]), (72.0, {}, False))
        self.assertEqual(out["csat"]["score"], 3.0)

    def test_empty_stages_do_not_crash(self):
        self.assertIsNone(S.score_call({})["quality"]["score"])


def rec(score, sentiment="positive", intent="billing", date="2024-04-01", csat=4.0, **kw):
    base = {"date": date, "duration": 300, "score": score, "csat": csat, "skills": {"Empathy": 80}, "sentiment": sentiment,
            "intent": intent, "strengths": [], "improvements": [], "coaching": []}
    base.update(kw)
    return base


class ReportTests(SimpleTestCase):
    def test_basic_aggregation(self):
        recs = [rec(80, "positive", "billing"), rec(90, "negative", "billing"), rec(70, "neutral", "technical_issue")]
        r = R.build_report(recs)
        self.assertEqual((r["score"], r["totalCalls"], r["avgDuration"]), (80, 3, 300))
        self.assertEqual((r["positivePercent"], r["negativePercent"], r["neutralPercent"]), (33, 33, 33))
        self.assertEqual(r["topics"], [{"topic": "Billing", "count": 2}, {"topic": "Technical issue", "count": 1}])
        self.assertEqual(r["csatScore"], 4.0)
        self.assertEqual(r["rating"], "good")

    def test_empty_period_does_not_crash(self):
        r = R.build_report([])
        self.assertEqual((r["score"], r["totalCalls"], r["trend"], r["rating"]), (None, 0, "stable", "unknown"))

    def test_unscored_calls_count_but_do_not_pull_the_average(self):
        r = R.build_report([rec(80), rec(None, csat=None)])
        self.assertEqual((r["score"], r["totalCalls"]), (80, 2))

    def test_trend_against_previous_period(self):
        recs = [rec(80), rec(82)]
        self.assertEqual(R.build_report(recs, previous_score=70)["trend"], "up")
        self.assertEqual(R.build_report(recs, previous_score=95)["trend"], "down")
        self.assertEqual(R.build_report(recs, previous_score=80)["trend"], "stable")

    def test_trend_inside_the_period_when_there_is_no_previous_one(self):
        self.assertEqual(R.trend([60, 62, 80, 82], None), "up")
        self.assertEqual(R.trend([90, 88, 70, 72], None), "down")
        self.assertEqual(R.trend([80, 80], None), "stable")  # too few calls to say

    def test_top_items_merge_identical_sentences_and_keep_order(self):
        lists = [["Clear greeting", "Calm tone"], ["calm  tone"], ["Fast answer"]]
        self.assertEqual(R.top_items(lists), ["Calm tone", "Clear greeting", "Fast answer"])
        self.assertEqual(len(R.top_items([["a", "b", "c", "d"]])), 3)

    def test_consistency(self):
        self.assertEqual(R.consistency([80, 80, 80]), 100)
        self.assertLess(R.consistency([50, 100]), R.consistency([78, 82]))
        self.assertIsNone(R.consistency([80]))
        self.assertEqual(R.consistency([0, 100] * 10), 0)  # floored

    def test_percentile_and_rating(self):
        self.assertEqual(R.percentile(80, [60, 70, 80, 90]), 75)
        self.assertIsNone(R.percentile(80, []))
        self.assertEqual([R.rating(s) for s in (90, 75, 60, 40)], ["excellent", "good", "fair", "needs_improvement"])

    def test_top_skills_are_sorted_best_first(self):
        recs = [rec(80, skills={"Empathy": 60, "Problem Solving": 90}), rec(80, skills={"Empathy": 70})]
        self.assertEqual(R.build_report(recs)["topSkills"], [{"skill": "Problem Solving", "score": 90}, {"skill": "Empathy", "score": 65}])

    def test_report_has_the_keys_the_frontend_expects(self):
        expected = {"score", "trend", "totalCalls", "avgDuration", "strengths", "improvements", "recommendations", "topSkills",
                    "positivePercent", "negativePercent", "neutralPercent", "topics", "consistencyScore", "percentile", "csatScore", "rating",
                    "resolutionRate", "resolvedCalls", "unresolvedCalls", "sentimentShift", "avgTalkRatio", "avgLongestSilence",
                    "interruptionsPerCall", "scoreDistribution", "callsToReview"}
        self.assertEqual(set(R.build_report([rec(80)])), expected)

    def test_new_kpis(self):
        recs = [
            rec(90, resolution="resolved", trajectory="improved", talk_ratio=1.0, longest_silence=2.0, agent_interruptions=0, call_id=1),
            rec(55, resolution="unresolved", trajectory="worsened", talk_ratio=3.0, longest_silence=6.0, agent_interruptions=2, call_id=2),
            rec(70, resolution="unclear", trajectory="stable", call_id=3),
            rec(None, call_id=4),
        ]
        r = R.build_report(recs)
        self.assertEqual((r["resolutionRate"], r["resolvedCalls"], r["unresolvedCalls"]), (33, 1, 2))
        self.assertEqual(r["sentimentShift"], {"improved": 1, "stable": 1, "worsened": 1, "tracked": 3})
        self.assertEqual((r["avgTalkRatio"], r["avgLongestSilence"], r["interruptionsPerCall"]), (2.0, 4.0, 1.0))
        self.assertEqual(r["scoreDistribution"], {"excellent": 1, "good": 1, "needsWork": 1})
        self.assertEqual(len(r["callsToReview"]), 1)
        self.assertEqual((r["callsToReview"][0]["callId"], r["callsToReview"][0]["reasons"]),
                         (2, ["low score", "unresolved", "customer sentiment worsened"]))

    def test_new_kpis_are_none_when_there_is_no_data(self):
        r = R.build_report([rec(80)])
        self.assertEqual((r["resolutionRate"], r["avgTalkRatio"], r["avgLongestSilence"], r["interruptionsPerCall"]), (None, None, None, None))
        self.assertEqual((r["sentimentShift"]["tracked"], r["callsToReview"]), (0, []))

    def test_call_record_reads_behavior_resolution_and_trajectory(self):
        stages = {"llm": {"analysis": {"resolution": "resolved"}}, "sentiment": {"summary": {"trajectory": "improved"}},
                  "behavioral": {"analysis": {"words_per_minute": {"talk_ratio": 1.5}, "silence_analysis": {"longest_silence": 3.2},
                                              "interruption_analysis": {"agent_interruptions": 1}}}}
        scores = {"quality": {"score": 70.0}, "csat": {"score": 2.5}, "skills": {}}
        r = R.call_record(stages, scores, "2024-04-01", 200, call_id=9)
        self.assertEqual((r["call_id"], r["resolution"], r["trajectory"], r["talk_ratio"], r["longest_silence"], r["agent_interruptions"]),
                         (9, "resolved", "improved", 1.5, 3.2, 1))

    def test_call_record_reads_the_pipeline_stages(self):
        stages = {"llm": {"analysis": {"intent": "billing", "strengths": ["a"], "improvements": ["b"], "coaching": ["c"]}},
                  "sentiment": {"summary": {"overall": "negative"}}}
        scores = {"quality": {"score": 70.0}, "csat": {"score": 2.5}, "skills": {"Empathy": 60}}
        r = R.call_record(stages, scores, "2024-04-01", 200)
        self.assertEqual((r["score"], r["csat"], r["sentiment"], r["intent"], r["coaching"]), (70.0, 2.5, "negative", "billing", ["c"]))


class PeriodSummaryTests(SimpleTestCase):
    REPORT = {"score": 82, "trend": "up", "totalCalls": 40, "strengths": ["Clear greeting"], "improvements": ["Confirm next steps"],
              "recommendations": [], "topSkills": [{"skill": "Empathy", "score": 90}], "positivePercent": 70, "negativePercent": 10,
              "neutralPercent": 20, "topics": [], "consistencyScore": 80, "csatScore": 4.2, "rating": "good"}

    def make(self, *items, key="k"):
        sent = []

        def send(url, headers, body, timeout):
            sent.append(body)
            item = items[len(sent) - 1]
            if isinstance(item, Exception):
                raise item
            return item

        return LLMClient(api_key=key, model="m", send=send, sleep=lambda s: None), sent

    def ok(self, content):
        return LLMResponse(200, {"model": "m", "choices": [{"message": {"content": content}}], "usage": {}})

    def test_template_without_key_says_it_is_not_ai(self):
        out = RS.summarize_period(self.REPORT, LLMClient(api_key=""))
        self.assertFalse(out["aiGenerated"])
        self.assertIn("82/100", out["executiveSummary"])
        self.assertIn("Empathy", out["executiveSummary"])

    def test_empty_report_gets_a_safe_text(self):
        out = RS.template_summary({"score": None})
        self.assertIn("Not enough", out["summary"])

    def test_llm_text_is_used_and_cached(self):
        good = json.dumps({"summary": "A strong month with improving scores.", "executive_summary": "Scores rose. Empathy is the strength. Confirm next steps."})
        c, sent = self.make(self.ok(good))
        d = Path(tempfile.mkdtemp())
        first = RS.summarize_period(self.REPORT, c, d)
        second = RS.summarize_period(self.REPORT, c, d)  # a 2nd network call would raise IndexError
        self.assertTrue(first["aiGenerated"])
        self.assertEqual(first, second)
        self.assertEqual(len(sent), 1)

    def test_only_aggregated_numbers_are_sent_to_the_llm(self):
        c, sent = self.make(self.ok("{}"))
        RS.summarize_period({**self.REPORT, "agentEmail": "private@x.test", "agentName": "Real Name"}, c, Path(tempfile.mkdtemp()))
        prompt = sent[0]["messages"][0]["content"]
        self.assertNotIn("private@x.test", prompt)
        self.assertNotIn("Real Name", prompt)
        self.assertIn("Clear greeting", prompt)

    def test_bad_answer_or_provider_failure_falls_back_to_the_template(self):
        for bad in (self.ok("not json"), self.ok('{"summary": "short"}'), LLMResponse(500, {})):
            c, _ = self.make(bad, bad, bad, bad)
            out = RS.summarize_period(self.REPORT, c, Path(tempfile.mkdtemp()))
            self.assertFalse(out["aiGenerated"])

    def test_network_failure_falls_back(self):
        c, _ = self.make(*[TimeoutError()] * 4)
        self.assertFalse(RS.summarize_period(self.REPORT, c, Path(tempfile.mkdtemp()))["aiGenerated"])
