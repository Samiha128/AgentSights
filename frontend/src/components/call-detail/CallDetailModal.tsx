"use client";

import { useEffect, useRef, useState } from "react";
import { CalendarDays, Clock3, Gauge, Headphones, Phone, Quote, Sparkles } from "lucide-react";
import { Badge, CSATBadge, Modal } from "@/components/ui";
import { callsApi } from "@/lib/api";
import { errorMessage, formatDuration, mapCallDetail } from "@/lib/mappers";
import type { CallDetail } from "@/lib/types";
import CallKpis from "./CallKpis";

interface CallDetailModalProps {
  callId: number;
  onClose: () => void;
}

function formatDate(value: string): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

const SENTIMENT_VARIANT = {
  positive: "success",
  neutral: "info",
  negative: "danger",
} as const;

const STATUS_VARIANT = { analyzed: "success", pending: "warning", failed: "danger" } as const;

const label = (value: string) => value.replace(/_/g, " ");

function List({ title, items }: { title: string; items: string[] }) {
  if (items.length === 0) return null;
  return (
    <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-4">
      <h4 className="mb-2 text-[12px] font-semibold uppercase tracking-wide text-slate-400">{title}</h4>
      <ul className="space-y-1.5 text-[13px] text-slate-300">
        {items.map((item, i) => (
          <li key={i}>• {item}</li>
        ))}
      </ul>
    </div>
  );
}

/**
 * Sample recordings ship with the frontend in /public/samples. A call whose original file name matches one
 * of them (the demo calls do) can be played here, so a visitor can LISTEN and then compare with the results.
 * Calls without a matching file simply show no player.
 */
function sampleAudioUrl(filename: string): string | null {
  const base = filename.split(/[\\/]/).pop() ?? "";
  if (!base) return null;
  return `/samples/${encodeURIComponent(base.replace(/\.[a-z0-9]+$/i, ".mp3"))}`;
}

function clock(sec: number): string {
  const s = Math.max(0, Math.floor(sec));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

function AudioWithTranscript({ src, turns }: { src: string; turns: CallDetail["turns"] }) {
  const audioRef = useRef<HTMLAudioElement>(null);
  const [now, setNow] = useState(0);
  const [missing, setMissing] = useState(false);
  const timed = !missing && turns.length > 0 && turns.every((t) => typeof t.start === "number");
  const activeIndex = timed ? turns.findIndex((t) => now >= (t.start as number) && now < (t.end as number)) : -1;

  const seek = (t: number) => {
    const el = audioRef.current;
    if (!el) return;
    el.currentTime = t;
    void el.play().catch(() => undefined);
  };

  return (
    <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-5">
      <h3 className="mb-1 flex items-center gap-2 text-sm font-semibold text-white">
        <Headphones className="h-4 w-4 text-[#a5b4fc]" />
        Listen and compare
      </h3>
      <p className="mb-3 text-[12px] text-slate-500">
        Press play and read along. Click a line to jump to it, then check the sentiment, rubric and coaching above against what you hear.
      </p>
      {missing && <p className="mb-2 text-[12px] text-amber-300/80">The audio file for this call is not available here, showing the transcript only.</p>}
      {!missing && <audio
        ref={audioRef}
        src={src}
        controls
        preload="metadata"
        className="w-full"
        onTimeUpdate={(e) => setNow(e.currentTarget.currentTime)}
        onError={() => setMissing(true)}
      />}
      {turns.length > 0 && (
        <ul className="mt-4 max-h-64 space-y-1.5 overflow-y-auto pr-1 text-[13px]">
          {turns.map((turn, i) => {
            const active = i === activeIndex;
            const body = (
              <>
                <span className={`mr-2 text-[11px] font-semibold uppercase ${turn.role === "customer" ? "text-amber-300" : "text-sky-300"}`}>
                  {turn.role}
                </span>
                {timed && <span className="mr-2 text-[11px] tabular-nums text-slate-600">{clock(turn.start as number)}</span>}
                {turn.text}
              </>
            );
            return (
              <li key={i}>
                {timed ? (
                  <button
                    type="button"
                    onClick={() => seek(turn.start as number)}
                    className={`w-full rounded-lg px-2.5 py-1.5 text-left transition-colors ${
                      active ? "bg-[#7c5cfc]/15 text-white ring-1 ring-[#8b85ff]/30" : "text-slate-400 hover:bg-white/[0.04]"
                    }`}
                  >
                    {body}
                  </button>
                ) : (
                  <p className="px-2.5 py-1.5 text-slate-400">{body}</p>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

export default function CallDetailModal({ callId, onClose }: CallDetailModalProps) {
  const [call, setCall] = useState<CallDetail | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false; // the user may close the modal (or open another call) before the answer arrives
    setCall(null);
    setError("");
    callsApi
      .getCallDetail(callId)
      .then((res) => !cancelled && setCall(mapCallDetail(res.data)))
      .catch((err) => !cancelled && setError(errorMessage(err, "This recording is not available.")));
    return () => {
      cancelled = true;
    };
  }, [callId]);

  return (
    <Modal
      open
      onClose={onClose}
      size="lg"
      title="Call details"
      description={call ? `Recording #${call.id} · ${call.agentName}` : "Recording details"}
    >
      {error ? (
        <div className="rounded-xl border border-dashed border-white/10 bg-white/[0.02] px-5 py-10 text-center text-sm text-slate-400" role="alert">
          {error}
        </div>
      ) : !call ? (
        <div className="h-48 animate-pulse rounded-xl bg-white/[0.04]" aria-busy="true" aria-label="Loading call" />
      ) : (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center gap-3">
            {call.sentiment && <Badge variant={SENTIMENT_VARIANT[call.sentiment]}>{call.sentiment}</Badge>}
            <Badge variant={STATUS_VARIANT[call.status]}>{call.status}</Badge>
            {call.intent && <Badge variant="info">{label(call.intent)}</Badge>}
            {call.resolution && <Badge variant={call.resolution === "resolved" ? "success" : "warning"}>{call.resolution}</Badge>}
            {call.estimatedCsat != null && (
              <span title="Estimated from sentiment, resolution and agent quality (rule-based, not a survey)">
                <CSATBadge score={call.estimatedCsat} />
              </span>
            )}
          </div>

          {call.status === "failed" && call.errorMessage && (
            <p className="rounded-lg border border-rose-400/20 bg-rose-500/[0.06] p-3 text-[13px] text-rose-200">{call.errorMessage}</p>
          )}

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-4">
              <div className="mb-2 grid h-9 w-9 place-items-center rounded-lg border border-[#8b85ff]/20 bg-[#7c5cfc]/10">
                <CalendarDays className="h-4 w-4 text-[#a5b4fc]" />
              </div>
              <p className="text-[11px] uppercase tracking-wide text-slate-500">Date</p>
              <p className="mt-1 text-sm font-medium text-white">{formatDate(call.callDate)}</p>
            </div>
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-4">
              <div className="mb-2 grid h-9 w-9 place-items-center rounded-lg border border-sky-400/20 bg-sky-400/10">
                <Clock3 className="h-4 w-4 text-sky-300" />
              </div>
              <p className="text-[11px] uppercase tracking-wide text-slate-500">Duration</p>
              <p className="mt-1 text-sm font-medium text-white">{formatDuration(call.duration)}</p>
            </div>
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-4">
              <div className="mb-2 grid h-9 w-9 place-items-center rounded-lg border border-emerald-400/20 bg-emerald-400/10">
                <Gauge className="h-4 w-4 text-emerald-300" />
              </div>
              <p className="text-[11px] uppercase tracking-wide text-slate-500">Quality score</p>
              <p className="mt-1 text-sm font-medium text-white">{call.score != null ? `${call.score}/100` : "—"}</p>
            </div>
          </div>

          <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-5">
            <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold text-white">
              <Sparkles className="h-4 w-4 text-[#a5b4fc]" />
              Summary
            </h3>
            <p className="text-[13px] leading-relaxed text-slate-400">
              {call.summary ?? "No AI summary for this call (it needs an LLM key, or the call is still being analysed)."}
            </p>
          </div>

          <CallKpis kpis={call.kpis} />

          <div className="grid gap-3 sm:grid-cols-3">
            <List title="Strengths" items={call.strengths} />
            <List title="To improve" items={call.improvements} />
            <List title="Coaching" items={call.coaching} />
          </div>

          {call.rubric.length > 0 && (
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-5">
              <h3 className="mb-3 text-sm font-semibold text-white">Agent rubric</h3>
              <ul className="space-y-3">
                {call.rubric.map((item) => (
                  <li key={item.criterion} className="text-[13px]">
                    <div className="flex items-center justify-between text-slate-300">
                      <span className="capitalize">{label(item.criterion)}</span>
                      <span className="font-semibold text-white">{item.score}/5</span>
                    </div>
                    <p className="mt-1 flex gap-1.5 text-[12px] italic text-slate-500">
                      <Quote className="mt-0.5 h-3 w-3 shrink-0" />
                      {item.evidence}
                    </p>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {sampleAudioUrl(call.originalFilename) ? (
            <AudioWithTranscript src={sampleAudioUrl(call.originalFilename) as string} turns={call.turns} />
          ) : (
            call.turns.length > 0 && (
              <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-5">
                <h3 className="mb-3 text-sm font-semibold text-white">Transcript</h3>
                <ul className="max-h-60 space-y-2 overflow-y-auto pr-1 text-[13px]">
                  {call.turns.map((turn, i) => (
                    <li key={i} className="text-slate-400">
                      <span className={`mr-2 text-[11px] font-semibold uppercase ${turn.role === "customer" ? "text-amber-300" : "text-sky-300"}`}>
                        {turn.role}
                      </span>
                      {turn.text}
                    </li>
                  ))}
                </ul>
              </div>
            )
          )}

          <div className="flex items-center gap-2 text-[12px] text-slate-500">
            <Phone className="h-3.5 w-3.5" />
            Agent: {call.agentName}
          </div>
        </div>
      )}
    </Modal>
  );
}
