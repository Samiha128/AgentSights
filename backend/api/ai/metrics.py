"""مقاييس الجودة. 'يبدو جيدًا' ليس مقياسًا؛ WER رقم يمكن تتبعه عبر الزمن."""
import re


def normalize(text: str) -> list[str]:
    return re.sub(r"[^a-z0-9' ]+", " ", text.lower()).split()


def wer(reference: str, hypothesis: str) -> float:
    """Word Error Rate = (استبدال + حذف + إضافة) / عدد كلمات المرجع. 0 = مثالي."""
    ref, hyp = normalize(reference), normalize(hypothesis)
    if not ref:
        return 0.0 if not hyp else 1.0
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        cur = [i]
        for j, h in enumerate(hyp, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h)))
        prev = cur
    return prev[-1] / len(ref)


def role_accuracy(truth_turns: list[dict], pred_turns, step: float = 0.05) -> dict:
    """
    تقييم الأدوار على شبكة زمنية (كل 50 مللي ثانية). نفصل نوعين مختلفين من الخطأ:
      - misattributed: الإطار فيه كلام متوقَّع، لكن لدور خاطئ  ← خطأ حقيقي في الفصل
      - uncovered:     المرجع يقول إن أحدًا يتكلم، ولم ننسب الإطار لأحد (هوامش الصمت حول الكلمات، فجوات)
    accuracy = إجمالي الإطارات الصحيحة؛ attribution_accuracy = الصحيحة من الإطارات التي نسبناها فعلًا.
    إطارات التداخل في المرجع (متحدثان معًا) تُستثنى ويُبلَّغ عددها.
    pred_turns: كائنات لها .role .start .end
    """
    end = max(t["end"] for t in truth_turns)
    correct = wrong = uncovered = overlap_frames = 0
    for i in range(int(end / step) + 1):
        x = i * step
        truth = {t["speaker"] for t in truth_turns if t["start"] <= x < t["end"]}
        if not truth:
            continue
        if len(truth) > 1:
            overlap_frames += 1
            continue
        pred = {p.role for p in pred_turns if p.start <= x < p.end}
        if not pred:
            uncovered += 1
        elif pred == truth:
            correct += 1
        else:
            wrong += 1
    total = correct + wrong + uncovered
    attributed = correct + wrong
    return {
        "accuracy": correct / total if total else 0.0,
        "attribution_accuracy": correct / attributed if attributed else 0.0,
        "misattributed_frames": wrong,
        "uncovered_frames": uncovered,
        "frames": total,
        "overlap_frames_skipped": overlap_frames,
    }
