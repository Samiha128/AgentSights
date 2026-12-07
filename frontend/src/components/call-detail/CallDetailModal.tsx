"use client";

import { CalendarDays, Clock3, Gauge, Phone, Sparkles } from "lucide-react";
import { Badge, Modal } from "@/components/ui";
import { CSATBadge } from "@/components/ui";
import { DEMO_CALLS } from "@/lib/demoData";

interface CallDetailModalProps {
  callId: number;
  onClose: () => void;
}

function formatDuration(seconds: number): string {
  const minutes = Math.floor(seconds / 60);
  return `${minutes}:${String(seconds % 60).padStart(2, "0")}`;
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

export default function CallDetailModal({
  callId,
  onClose,
}: CallDetailModalProps) {
  const call = DEMO_CALLS.find((item) => item.id === callId);

  return (
    <Modal
      open
      onClose={onClose}
      size="lg"
      title="Call details"
      description={call ? `Recording #${call.id} · ${call.agent_name}` : "Recording details"}
    >
      {!call ? (
        <div className="rounded-xl border border-dashed border-white/10 bg-white/[0.02] px-5 py-10 text-center text-sm text-slate-400">
          This recording is no longer available in the demo dataset.
        </div>
      ) : (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center gap-3">
            <Badge variant={SENTIMENT_VARIANT[call.sentiment]}>
              {call.sentiment}
            </Badge>
            <Badge
              variant={
                call.status === "analyzed"
                  ? "success"
                  : call.status === "pending"
                    ? "warning"
                    : "danger"
              }
            >
              {call.status}
            </Badge>
            {call.predicted_csat != null && (
              <CSATBadge score={call.predicted_csat} />
            )}
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-4">
              <div className="mb-2 grid h-9 w-9 place-items-center rounded-lg border border-[#8b85ff]/20 bg-[#7c5cfc]/10">
                <CalendarDays className="h-4 w-4 text-[#a5b4fc]" />
              </div>
              <p className="text-[11px] uppercase tracking-wide text-slate-500">
                Date
              </p>
              <p className="mt-1 text-sm font-medium text-white">
                {formatDate(call.call_date)}
              </p>
            </div>
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-4">
              <div className="mb-2 grid h-9 w-9 place-items-center rounded-lg border border-sky-400/20 bg-sky-400/10">
                <Clock3 className="h-4 w-4 text-sky-300" />
              </div>
              <p className="text-[11px] uppercase tracking-wide text-slate-500">
                Duration
              </p>
              <p className="mt-1 text-sm font-medium text-white">
                {formatDuration(call.duration)}
              </p>
            </div>
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-4">
              <div className="mb-2 grid h-9 w-9 place-items-center rounded-lg border border-emerald-400/20 bg-emerald-400/10">
                <Gauge className="h-4 w-4 text-emerald-300" />
              </div>
              <p className="text-[11px] uppercase tracking-wide text-slate-500">
                Behavioral score
              </p>
              <p className="mt-1 text-sm font-medium text-white">
                {call.score}/100
              </p>
            </div>
          </div>

          <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-5">
            <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold text-white">
              <Sparkles className="h-4 w-4 text-[#a5b4fc]" />
              Demo analysis summary
            </h3>
            <p className="text-[13px] leading-relaxed text-slate-400">
              {call.sentiment === "positive"
                ? "The customer conversation stayed constructive and ended with a clear resolution."
                : call.sentiment === "neutral"
                  ? "The exchange was factual with a neutral tone and a complete hand-off."
                  : "The conversation included friction; coaching on empathy and next steps is recommended."}
            </p>
          </div>

          <div className="flex items-center gap-2 text-[12px] text-slate-500">
            <Phone className="h-3.5 w-3.5" />
            Agent: {call.agent_name} (@{call.agent_username})
          </div>
        </div>
      )}
    </Modal>
  );
}
