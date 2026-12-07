"""ملخص التحليل السلوكي: يحوّل الأرقام إلى حالة ووصف ومشكلات ونقاط قوة. النصوص والعتبات مطابقة للمشروع المرجعي."""

_UNKNOWN = lambda label: {"status": "unknown", "description": f"No {label} data available"}


def _pacing(w: dict) -> dict:
    if not w:
        return {"status": "unknown", "description": "No pacing data available"}
    wpm, pacing, ratio = w.get("agent_wpm", 0), w.get("agent_pacing", "unknown"), w.get("talk_ratio", 0)
    parts = []
    if pacing == "optimal":
        parts.append(f"Agent speaking pace is optimal at {wpm} WPM")
    elif pacing == "too_fast":
        parts.append(f"Agent speaking too fast at {wpm} WPM (should be 120-180)")
    elif pacing == "too_slow":
        parts.append(f"Agent speaking too slow at {wpm} WPM (should be 120-180)")
    else:
        parts.append(f"Agent WPM: {wpm}")
    if ratio > 3.0:
        parts.append(f"Agent dominating conversation (talk ratio: {ratio}:1)")
    elif ratio > 2.0:
        parts.append(f"Agent talking significantly more (talk ratio: {ratio}:1)")
    return {"status": "good" if pacing == "optimal" else "needs_attention", "agent_wpm": wpm,
            "customer_wpm": w.get("customer_wpm", 0), "agent_pacing": pacing, "talk_ratio": ratio, "description": ". ".join(parts)}


def _silence(s: dict) -> dict:
    if not s:
        return _UNKNOWN("silence")
    pct, longest = s.get("silence_percentage", 0), s.get("longest_silence", 0)
    status = "concerning" if pct > 30 else "moderate" if pct > 20 else "normal"
    parts = [f"High silence percentage ({pct}%) indicates awkward pauses" if pct > 30
             else f"Moderate silence percentage ({pct}%)" if pct > 20 else f"Normal silence levels ({pct}%)"]
    if longest > 5.0:
        parts.append(f"Longest pause was {longest} seconds")
    return {"status": status, "silence_count": s.get("silence_count", 0), "silence_percentage": pct,
            "avg_silence_duration": s.get("avg_silence_duration", 0), "longest_silence": longest, "description": ". ".join(parts)}


def _interruptions(i: dict) -> dict:
    if not i:
        return _UNKNOWN("interruption")
    a, c = i.get("agent_interruptions", 0), i.get("customer_interruptions", 0)
    status = "problematic" if a >= 5 else "concerning" if a >= 3 else "acceptable"
    if a >= 5:
        parts = [f"Agent interrupted customer {a} times (excessive)"]
    elif a >= 3:
        parts = [f"Agent interrupted customer {a} times (needs improvement)"]
    elif a > 0:
        parts = [f"Agent interrupted customer {a} time(s)"]
    else:
        parts = ["No agent interruptions detected"]
    if c > 0:
        parts.append(f"Customer interrupted {c} time(s)")
    return {"status": status, "total_interruptions": i.get("interruption_count", 0), "agent_interruptions": a,
            "customer_interruptions": c, "description": ". ".join(parts)}


def _response(r: dict) -> dict:
    if not r:
        return _UNKNOWN("response time")
    avg, assessment = r.get("avg_agent_response_time", 0), r.get("agent_response_assessment", "unknown")
    status = "good" if assessment == "optimal" else "moderate" if assessment in ("acceptable", "too_quick") else "needs_attention"
    desc = {"optimal": f"Agent response time is optimal ({avg}s)",
            "too_slow": f"Agent responds too slowly ({avg}s, should be <2s)",
            "too_quick": f"Agent responds very quickly ({avg}s, may not be listening)"}.get(assessment, f"Agent average response time: {avg}s")
    return {"status": status, "avg_agent_response_time": avg, "response_assessment": assessment, "description": desc}


def _questions(q: dict) -> dict:
    if not q:
        return _UNKNOWN("question")
    n, rate, pattern = q.get("agent_questions", 0), q.get("agent_question_rate", 0), q.get("question_pattern", "unknown")
    if pattern == "good":
        desc = f"Good question pattern ({n} questions asked)"
    else:
        desc = f"Agent asked too few questions ({n} questions)" if rate < 0.2 else f"Agent asked too many questions ({n} questions)"
    return {"status": "good" if pattern == "good" else "needs_improvement", "agent_questions": n, "question_rate": rate,
            "question_pattern": pattern, "description": desc}


def _listening(l: dict) -> dict:
    if not l:
        return _UNKNOWN("listening")
    n, rate, a = l.get("acknowledgment_count", 0), l.get("acknowledgment_rate", 0), l.get("listening_assessment", "unknown")
    status = a if a in ("excellent", "good") else "needs_improvement"
    desc = {"excellent": f"Excellent active listening ({n} acknowledgments)",
            "good": f"Good active listening ({n} acknowledgments)"}.get(a, f"Poor active listening (only {n} acknowledgments)")
    return {"status": status, "acknowledgment_count": n, "acknowledgment_rate": rate, "listening_assessment": a, "description": desc}


def _narrative(p, s, i, r, q, l, score, assessment) -> str:
    parts = [f"Overall behavioral score: {score}/100 ({assessment})", p.get("description", "")]
    if i.get("status") in ("concerning", "problematic"):
        parts.append(i["description"])
    if r.get("status") != "good":
        parts.append(r.get("description", ""))
    if l.get("status") in ("excellent", "needs_improvement"):
        parts.append(l["description"])
    if s.get("status") in ("concerning", "moderate"):
        parts.append(s["description"])
    if q.get("status") == "needs_improvement":
        parts.append(q["description"])
    return " ".join(parts)


_SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def _issues(d: dict) -> list[dict]:
    out = []
    w, i, r = d.get("words_per_minute", {}), d.get("interruption_analysis", {}), d.get("response_time_analysis", {})
    l, s, q = d.get("active_listening", {}), d.get("silence_analysis", {}), d.get("question_analysis", {})
    if w.get("agent_pacing") == "too_fast":
        out.append({"type": "pacing", "severity": "medium", "description": f"Agent speaking too fast at {w.get('agent_wpm', 0)} WPM"})
    elif w.get("agent_pacing") == "too_slow":
        out.append({"type": "pacing", "severity": "low", "description": f"Agent speaking too slow at {w.get('agent_wpm', 0)} WPM"})
    if w.get("talk_ratio", 0) > 3.0:
        out.append({"type": "talk_ratio", "severity": "high", "description": f"Agent dominating conversation (talk ratio: {w['talk_ratio']}:1)"})
    n = i.get("agent_interruptions", 0)
    if n >= 5:
        out.append({"type": "interruptions", "severity": "high", "description": f"Agent interrupted customer {n} times"})
    elif n >= 3:
        out.append({"type": "interruptions", "severity": "medium", "description": f"Agent interrupted customer {n} times"})
    if r.get("agent_response_assessment") == "too_slow":
        out.append({"type": "response_time", "severity": "medium", "description": f"Agent responds too slowly ({r.get('avg_agent_response_time', 0)}s)"})
    if l.get("listening_assessment") == "needs_improvement":
        out.append({"type": "active_listening", "severity": "high", "description": f"Poor active listening (only {l.get('acknowledgment_count', 0)} acknowledgments)"})
    if s.get("silence_percentage", 0) > 30:
        out.append({"type": "silences", "severity": "medium", "description": f"High silence percentage ({s['silence_percentage']}%)"})
    if q.get("question_pattern") == "needs_improvement":
        out.append({"type": "questions", "severity": "low", "description": f"Suboptimal questioning pattern ({q.get('agent_questions', 0)} questions)"})
    return sorted(out, key=lambda x: _SEVERITY_ORDER.get(x["severity"], 3))


def _strengths(d: dict) -> list[dict]:
    out = []
    w, i, r = d.get("words_per_minute", {}), d.get("interruption_analysis", {}), d.get("response_time_analysis", {})
    l, q = d.get("active_listening", {}), d.get("question_analysis", {})
    if w.get("agent_pacing") == "optimal":
        out.append({"type": "pacing", "description": f"Optimal speaking pace at {w.get('agent_wpm', 0)} WPM"})
    if w.get("talk_ratio", 0) <= 1.5:
        out.append({"type": "talk_ratio", "description": f"Balanced conversation (talk ratio: {w.get('talk_ratio', 0)}:1)"})
    if i.get("agent_interruptions", 0) == 0:
        out.append({"type": "interruptions", "description": "No interruptions - agent let customer speak"})
    if r.get("agent_response_assessment") == "optimal":
        out.append({"type": "response_time", "description": f"Optimal response timing ({r.get('avg_agent_response_time', 0)}s)"})
    if l.get("listening_assessment") == "excellent":
        out.append({"type": "active_listening", "description": f"Excellent active listening ({l.get('acknowledgment_count', 0)} acknowledgments)"})
    elif l.get("listening_assessment") == "good":
        out.append({"type": "active_listening", "description": f"Good active listening ({l.get('acknowledgment_count', 0)} acknowledgments)"})
    if q.get("question_pattern") == "good":
        out.append({"type": "questions", "description": f"Good questioning pattern ({q.get('agent_questions', 0)} questions)"})
    return out


def _empty() -> dict:
    no = {"status": "unknown", "description": "No data"}
    return {"summary": "No behavioral data available.", "overall_score": 0.0, "overall_assessment": "unknown",
            "pacing_analysis": dict(no), "silence_analysis": dict(no), "interruption_analysis": dict(no),
            "response_analysis": dict(no), "question_analysis": dict(no), "listening_analysis": dict(no),
            "key_issues": [], "key_strengths": []}


def summarize_behavior(d: dict) -> dict:
    if not d or d.get("behavioral_score", 0) == 0:
        return _empty()
    p, s = _pacing(d.get("words_per_minute", {})), _silence(d.get("silence_analysis", {}))
    i, r = _interruptions(d.get("interruption_analysis", {})), _response(d.get("response_time_analysis", {}))
    q, l = _questions(d.get("question_analysis", {})), _listening(d.get("active_listening", {}))
    score, assessment = d["behavioral_score"], d.get("overall_assessment", "unknown")
    return {"summary": _narrative(p, s, i, r, q, l, score, assessment), "overall_score": score, "overall_assessment": assessment,
            "pacing_analysis": p, "silence_analysis": s, "interruption_analysis": i, "response_analysis": r,
            "question_analysis": q, "listening_analysis": l, "key_issues": _issues(d), "key_strengths": _strengths(d)}
