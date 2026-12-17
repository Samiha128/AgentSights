import type { CallKpis as Kpis } from "@/lib/types";

// Same cut-offs as the backend (ai/sentiment.py OVERALL_THRESHOLD, ai/behavior_summary.py): one rule, two places to read it.
const SENTIMENT_CUT = 0.25;
const label = (v: number) => (v >= SENTIMENT_CUT ? "positive" : v <= -SENTIMENT_CUT ? "negative" : "neutral");
const TONE = { good: "text-emerald-300", warn: "text-amber-300", bad: "text-rose-300", none: "text-white" } as const;

function Tile({ title, value, hint, tone = "none" }: { title: string; value: string; hint: string; tone?: keyof typeof TONE }) {
  return (
    <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-4" title={hint}>
      <p className="text-[11px] uppercase tracking-wide text-slate-500">{title}</p>
      <p className={`mt-1 text-base font-semibold ${TONE[tone]}`}>{value}</p>
      <p className="mt-1 text-[11px] leading-snug text-slate-500">{hint}</p>
    </div>
  );
}

/** The behaviour and sentiment numbers of one call, with a plain-language hint under each so a manager can read them. */
export default function CallKpis({ kpis }: { kpis: Kpis }) {
  const hasAny = Object.values(kpis).some((v) => v !== null);
  if (!hasAny) return null;

  const shift =
    kpis.customerStart !== null && kpis.customerEnd !== null
      ? `${label(kpis.customerStart)} → ${label(kpis.customerEnd)}`
      : "—";
  const shiftTone = kpis.trajectory === "improved" ? "good" : kpis.trajectory === "worsened" ? "bad" : "none";
  const ratio = kpis.talkRatio;
  const silence = kpis.longestSilence;
  const aInt = kpis.agentInterruptions;

  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
      <Tile
        title="Customer mood shift"
        value={kpis.trajectory ? `${shift} (${kpis.trajectory})` : shift}
        hint="How the customer felt in the first half of the call versus the second half."
        tone={shiftTone}
      />
      <Tile
        title="Talk ratio"
        value={ratio === null ? "—" : `${ratio.toFixed(1)} : 1`}
        hint="Agent words per customer word. Above 2:1 the agent is talking much more than listening."
        tone={ratio === null ? "none" : ratio > 3 ? "bad" : ratio > 2 ? "warn" : "good"}
      />
      <Tile
        title="Longest silence"
        value={silence === null ? "—" : `${silence.toFixed(1)} s`}
        hint={kpis.silencePercent === null ? "The longest pause between two speakers." : `The longest pause. Silence is ${kpis.silencePercent}% of the call.`}
        tone={silence === null ? "none" : silence > 5 ? "warn" : "good"}
      />
      <Tile
        title="Interruptions"
        value={aInt === null ? "—" : `Agent ${aInt} · Customer ${kpis.customerInterruptions ?? 0}`}
        hint="Times one speaker started talking over the other (detected from overlapping voices)."
        tone={aInt === null ? "none" : aInt >= 3 ? "bad" : aInt > 0 ? "warn" : "good"}
      />
      <Tile
        title="Agent speaking pace"
        value={kpis.agentWpm === null ? "—" : `${Math.round(kpis.agentWpm)} words/min`}
        hint="Comfortable range is about 120 to 180 words per minute."
        tone={kpis.agentWpm === null ? "none" : kpis.agentWpm >= 120 && kpis.agentWpm <= 180 ? "good" : "warn"}
      />
    </div>
  );
}
