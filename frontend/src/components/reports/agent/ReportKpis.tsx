"use client";

import { useState } from "react";
import CallDetailModal from "@/components/call-detail";
import type { Report } from "./ReportListItem";

const card = "rounded-xl border border-white/[0.08] bg-white/[0.03] p-4";

function Kpi({ title, value, hint, tone = "text-white" }: { title: string; value: string; hint: string; tone?: string }) {
  return (
    <div className={card} title={hint}>
      <p className="text-[11px] uppercase tracking-wide text-slate-500">{title}</p>
      <p className={`mt-1 text-2xl font-bold ${tone}`}>{value}</p>
      <p className="mt-1 text-[11px] leading-snug text-slate-500">{hint}</p>
    </div>
  );
}

/**
 * The business KPIs of a weekly/monthly report: did the agent solve the customer's problem, did customers leave
 * happier than they arrived, how are the scores spread, and which calls a manager should open first.
 * Every number is computed from stored call results (no extra AI call), and hidden when the period had no data for it.
 */
export default function ReportKpis({ report }: { report: Report }) {
  const [openCall, setOpenCall] = useState<number | null>(null);
  const shift = report.sentimentShift;
  const dist = report.scoreDistribution;
  const distTotal = dist ? dist.excellent + dist.good + dist.needsWork : 0;
  const review = report.callsToReview ?? [];

  const hasAny = report.resolutionRate != null || (shift?.tracked ?? 0) > 0 || distTotal > 0 || report.avgTalkRatio != null || review.length > 0;
  if (!hasAny) return null;

  const rate = report.resolutionRate;
  const rateTone = rate == null ? "text-white" : rate >= 80 ? "text-emerald-300" : rate >= 60 ? "text-amber-300" : "text-rose-300";

  return (
    <div className="space-y-4">
      <h3 className="text-sm font-semibold text-white">Key performance indicators</h3>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {rate != null && (
          <Kpi
            title="Resolution rate"
            value={`${rate}%`}
            hint={`${report.resolvedCalls ?? 0} of ${(report.resolvedCalls ?? 0) + (report.unresolvedCalls ?? 0)} calls ended with the customer's problem solved.`}
            tone={rateTone}
          />
        )}
        {shift && shift.tracked > 0 && (
          <Kpi
            title="Customers who left happier"
            value={`${Math.round((100 * shift.improved) / shift.tracked)}%`}
            hint={`Mood improved in ${shift.improved} call(s), stayed the same in ${shift.stable}, got worse in ${shift.worsened}.`}
            tone={shift.worsened > shift.improved ? "text-rose-300" : "text-emerald-300"}
          />
        )}
        {report.avgTalkRatio != null && (
          <Kpi
            title="Talk ratio"
            value={`${report.avgTalkRatio.toFixed(1)} : 1`}
            hint="Agent words per customer word. Above 2:1 means the agent talks much more than they listen."
            tone={report.avgTalkRatio > 2 ? "text-amber-300" : "text-white"}
          />
        )}
        {report.avgLongestSilence != null && (
          <Kpi
            title="Longest silence (avg)"
            value={`${report.avgLongestSilence.toFixed(1)} s`}
            hint={
              report.interruptionsPerCall != null
                ? `Average longest pause per call. Agent interruptions: ${report.interruptionsPerCall.toFixed(1)} per call.`
                : "Average longest pause per call."
            }
            tone={report.avgLongestSilence > 5 ? "text-amber-300" : "text-white"}
          />
        )}
      </div>

      {dist && distTotal > 0 && (
        <div className={card}>
          <p className="text-[11px] uppercase tracking-wide text-slate-500">Score distribution</p>
          <div className="mt-3 flex h-3 overflow-hidden rounded-full bg-white/[0.06]" role="img" aria-label={`${dist.excellent} excellent, ${dist.good} good, ${dist.needsWork} needing work`}>
            <div className="bg-emerald-400" style={{ width: `${(100 * dist.excellent) / distTotal}%` }} />
            <div className="bg-amber-400" style={{ width: `${(100 * dist.good) / distTotal}%` }} />
            <div className="bg-rose-400" style={{ width: `${(100 * dist.needsWork) / distTotal}%` }} />
          </div>
          <div className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-[12px] text-slate-400">
            <span><span className="text-emerald-300">{dist.excellent}</span> excellent (80+)</span>
            <span><span className="text-amber-300">{dist.good}</span> good (60 to 79)</span>
            <span><span className="text-rose-300">{dist.needsWork}</span> need work (under 60)</span>
          </div>
        </div>
      )}

      {review.length > 0 && (
        <div className={card}>
          <p className="text-[11px] uppercase tracking-wide text-slate-500">Calls to review first</p>
          <ul className="mt-3 divide-y divide-white/[0.06]">
            {review.map((c, i) => (
              <li key={`${c.callId}-${i}`} className="flex items-center justify-between gap-3 py-2 text-[13px]">
                <span className="text-slate-300">
                  {c.date} · {c.score != null ? `score ${Math.round(c.score)}` : "no score"}
                  <span className="ml-2 text-[12px] text-slate-500">{c.reasons.join(", ")}</span>
                </span>
                {c.callId != null && (
                  <button type="button" onClick={() => setOpenCall(c.callId)} className="shrink-0 rounded-lg border border-white/10 px-3 py-1 text-xs text-slate-300 hover:border-white/20 hover:text-white">
                    Open call
                  </button>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
      {openCall !== null && <CallDetailModal callId={openCall} onClose={() => setOpenCall(null)} />}
    </div>
  );
}
