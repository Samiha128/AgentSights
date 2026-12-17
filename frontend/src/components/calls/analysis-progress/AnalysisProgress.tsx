"use client";

import { ComponentType, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  AudioLines,
  Check,
  CheckCircle2,
  Clock3,
  FileAudio,
  Gauge,
  Loader2,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import { Button } from "@/components/ui";
import { useAnalysisStore } from "@/store/analysisStore";
import { finishAnalysis, startAnalysis } from "@/lib/activeAnalysis";
import { callsApi } from "@/lib/api";
import { errorMessage, formatDuration, mapCallDetail } from "@/lib/mappers";
import type { CallDetail } from "@/lib/types";
import CallDetailModal from "@/components/call-detail";
import CallKpis from "@/components/call-detail/CallKpis";

/* eslint-disable @typescript-eslint/no-explicit-any */

const POLL_EVERY_MS = 3000;
const GIVE_UP_AFTER_MS = 60 * 60 * 1000; // stop watching (the server keeps working) after an hour
const QUOTA_RETRY_MS = 10000;

type Phase = "queued" | "uploading" | "processing" | "done" | "failed" | "slow";

interface StepInfo {
  name: string;
  status: "pending" | "running" | "ok" | "failed" | "skipped";
  ms?: number;
  pct?: number;
  reason?: string;
}

interface ProgressInfo {
  total_elapsed_sec: number | null;
  stage_elapsed_sec: number | null;
  current: string | null;
  phase: string | null;
  steps: StepInfo[];
  waiting_for_worker: boolean;
}

const STEP_LABEL: Record<string, string> = {
  transcription: "Transcription",
  diarization: "Speaker separation",
  behavioral: "Behaviour analysis",
  sentiment: "Sentiment",
  llm: "AI summary and coaching",
  scoring: "Scoring",
};

const PHASE_HINT: Record<string, string> = {
  loading_model: "loading the model (the first run downloads it, this can take minutes)",
  transcribing: "transcribing",
};

function fmtSeconds(s: number): string {
  const m = Math.floor(s / 60);
  return m > 0 ? `${m}m ${String(s % 60).padStart(2, "0")}s` : `${s}s`;
}

interface FileState {
  phase: Phase;
  callId?: number;
  message?: string; // error or note ("already uploaded")
  score?: number | null;
  sentiment?: string | null;
  csat?: number | null;
  duration?: number | null;
  detail?: CallDetail; // the full analysis, shown right under the file when it is done
  progress?: ProgressInfo;
  progressAt?: number; // when we received `progress` (ms), to keep the timers ticking between polls
}

/** Plays the file the user just uploaded straight from the browser's memory (nothing is downloaded again). */
function LocalAudio({ file }: { file: File }) {
  const [url, setUrl] = useState<string>("");
  useEffect(() => {
    const u = URL.createObjectURL(file); // created in an effect so React strict mode's double run cannot revoke a live URL
    setUrl(u);
    return () => URL.revokeObjectURL(u);
  }, [file]);
  if (!url) return null;
  return <audio controls preload="metadata" src={url} className="w-full" aria-label={`Recording: ${file.name}`} />;
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

function formatFileSize(bytes: number): string {
  if (bytes === 0) return "0 Bytes";
  const k = 1024;
  const sizes = ["Bytes", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${Math.round((bytes / Math.pow(k, i)) * 100) / 100} ${sizes[i]}`;
}

function sentimentTone(s?: string | null) {
  if (s === "positive") return "border-emerald-400/20 bg-emerald-400/10 text-emerald-300";
  if (s === "negative") return "border-amber-400/20 bg-amber-400/10 text-amber-300";
  return "border-sky-400/20 bg-sky-400/10 text-sky-300";
}

function MetricCard({ label, value, icon: Icon, tone }: { label: string; value: string; icon: ComponentType<{ className?: string }>; tone: string }) {
  return (
    <div className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-5 backdrop-blur-sm">
      <div className={`mb-3 flex h-9 w-9 items-center justify-center rounded-xl border ${tone}`}>
        <Icon className="h-4 w-4" />
      </div>
      <p className="text-[12px] text-slate-500">{label}</p>
      <p className="mt-1 text-xl font-semibold text-white">{value}</p>
    </div>
  );
}

const PHASE_LABEL: Record<Phase, string> = {
  queued: "Queued",
  uploading: "Uploading…",
  processing: "Analysing…",
  done: "Done",
  failed: "Failed",
  slow: "Still running",
};

function StepList({ info, receivedAt, now }: { info: ProgressInfo; receivedAt?: number; now: number }) {
  // Server timers + the seconds that passed since we received them.
  const drift = receivedAt ? Math.max(0, Math.round((now - receivedAt) / 1000)) : 0;
  const total = info.total_elapsed_sec === null ? null : info.total_elapsed_sec + drift;
  const stage = info.stage_elapsed_sec === null ? null : info.stage_elapsed_sec + drift;

  if (info.waiting_for_worker) {
    return <p className="mt-2 text-xs text-amber-300">Waiting for a worker to pick it up. If this lasts more than a minute, the worker is not running.</p>;
  }
  return (
    <div className="mt-3 space-y-1.5 border-t border-white/[0.05] pt-3">
      {total !== null && <p className="text-[11px] text-slate-500">Total time: {fmtSeconds(total)}</p>}
      {info.steps.map((st) => {
        const running = st.status === "running";
        const right =
          st.status === "ok" ? fmtSeconds(Math.round((st.ms ?? 0) / 1000))
          : running ? `${typeof st.pct === "number" ? `${st.pct}% · ` : ""}${stage !== null ? fmtSeconds(stage) : ""}`
          : st.status === "skipped" ? "skipped"
          : st.status === "failed" ? "failed"
          : "";
        return (
          <div key={st.name}>
            <div className="flex items-center gap-2 text-xs">
              <span className="w-4 shrink-0">
                {st.status === "ok" ? <Check className="h-3.5 w-3.5 text-emerald-300" />
                  : running ? <Loader2 className="h-3.5 w-3.5 animate-spin text-[#a5b4fc]" />
                  : st.status === "failed" ? <AlertTriangle className="h-3.5 w-3.5 text-rose-300" />
                  : <span className="block h-1.5 w-1.5 rounded-full bg-slate-600" />}
              </span>
              <span className={running ? "text-slate-200" : st.status === "pending" ? "text-slate-600" : "text-slate-400"}>
                {STEP_LABEL[st.name] ?? st.name}
              </span>
              {running && info.phase && PHASE_HINT[info.phase] && <span className="text-slate-500">· {PHASE_HINT[info.phase]}</span>}
              <span className="ml-auto text-slate-500">{right}</span>
            </div>
            {running && typeof st.pct === "number" && (
              <div className="ml-6 mt-1 h-1 overflow-hidden rounded-full bg-white/[0.06]">
                <div className="h-full rounded-full bg-gradient-to-r from-[#7c5cfc] to-[#22d3ee] transition-[width] duration-500" style={{ width: `${st.pct}%` }} />
              </div>
            )}
            {st.status === "skipped" && st.reason && <p className="ml-6 text-[11px] text-slate-600">{st.reason}</p>}
          </div>
        );
      })}
    </div>
  );
}

export default function AnalysisProgress({ onDone }: { onDone: () => void }) {
  const { files, clearFiles } = useAnalysisStore();
  const hasFiles = files.length > 0;
  const [states, setStates] = useState<FileState[]>(() => files.map(() => ({ phase: "queued" as Phase })));
  const startedRef = useRef(false); // React strict mode runs effects twice: never upload twice
  const cancelledRef = useRef(false);
  const [openCall, setOpenCall] = useState<number | null>(null);

  const patch = (i: number, p: Partial<FileState>) =>
    setStates((prev) => prev.map((s, idx) => (idx === i ? { ...s, ...p } : s)));

  useEffect(() => {
    cancelledRef.current = false;
    if (!hasFiles) {
      finishAnalysis();
      return;
    }
    if (startedRef.current) return;
    startedRef.current = true;
    startAnalysis();

    const analyse = async (i: number) => {
      const { file } = files[i];
      let callId: number | undefined;
      let note: string | undefined;

      // 1) real upload (retry while the per-agent queue quota is full)
      patch(i, { phase: "uploading" });
      for (;;) {
        try {
          const form = new FormData();
          form.append("audio_file", file);
          const { data } = await callsApi.uploadCall(form);
          callId = data.id;
          break;
        } catch (err: any) {
          const status = err?.response?.status;
          if (status === 409 && err.response.data?.call_id) {
            callId = err.response.data.call_id;
            note = "This recording was already uploaded; showing its existing analysis.";
            break;
          }
          if (status === 429 && !cancelledRef.current) {
            patch(i, { message: "Waiting for other recordings to finish…" });
            await sleep(QUOTA_RETRY_MS);
            continue;
          }
          patch(i, { phase: "failed", message: errorMessage(err, "Upload failed.") });
          return;
        }
      }

      // 2) poll until the backend finishes (or fails)
      patch(i, { phase: "processing", callId, message: note });
      const t0 = Date.now();
      while (!cancelledRef.current) {
        try {
          const { data: st } = await callsApi.getCallStatus(callId!);
          if (st.status === "completed") {
            const { data: c } = await callsApi.getCallDetail(callId!);
            patch(i, {
              phase: "done",
              score: c.score ?? c.behavioral_score ?? null,
              sentiment: c.sentiment ?? null,
              csat: c.estimated_csat ?? null,
              duration: c.duration_sec ?? null,
              detail: mapCallDetail(c),
            });
            return;
          }
          patch(i, { progress: st.progress, progressAt: Date.now() });
          if (st.status === "failed") {
            patch(i, { phase: "failed", message: st.error_message || "Analysis failed." });
            return;
          }
        } catch (err) {
          patch(i, { phase: "failed", message: errorMessage(err, "Could not read the analysis status.") });
          return;
        }
        if (Date.now() - t0 > GIVE_UP_AFTER_MS) {
          patch(i, { phase: "slow", message: "Taking longer than expected. It keeps running on the server: check My Calls later." });
          return;
        }
        await sleep(POLL_EVERY_MS);
      }
    };

    (async () => {
      // Start files one after another (gentle on the server); each keeps polling on its own.
      const jobs: Promise<void>[] = [];
      for (let i = 0; i < files.length && !cancelledRef.current; i++) {
        jobs.push(analyse(i));
        await sleep(400);
      }
      await Promise.all(jobs);
      finishAnalysis();
    })();

    return () => {
      cancelledRef.current = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [hasFiles]);

  // Re-render every second so the timers move between two polls.
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);

  const finished = states.length > 0 && states.every((s) => s.phase === "done" || s.phase === "failed" || s.phase === "slow");
  const done = states.filter((s) => s.phase === "done");
  const failedCount = states.filter((s) => s.phase === "failed").length;

  const scored = done.filter((s) => typeof s.score === "number");
  const averageScore = scored.length ? Math.round(scored.reduce((a, s) => a + (s.score as number), 0) / scored.length) : null;
  const positiveCount = done.filter((s) => s.sentiment === "positive").length;
  const totalSeconds = done.reduce((a, s) => a + (s.duration ?? 0), 0);
  const doneCount = states.filter((s) => s.phase === "done" || s.phase === "failed" || s.phase === "slow").length;
  const progress = states.length ? Math.round((doneCount / states.length) * 100) : 0;

  const stageIndex = useMemo(() => {
    if (finished) return 3;
    if (states.some((s) => s.phase === "processing")) return 1;
    return 0;
  }, [states, finished]);

  const handleDone = () => {
    cancelledRef.current = true;
    finishAnalysis();
    clearFiles();
    onDone();
  };

  if (!hasFiles) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <div className="w-full max-w-lg rounded-2xl border border-white/[0.08] bg-white/[0.03] p-8 text-center backdrop-blur-sm">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl border border-white/10 bg-white/[0.04]">
            <FileAudio className="h-6 w-6 text-slate-400" />
          </div>
          <h2 className="text-lg font-semibold text-white">No active analysis</h2>
          <p className="mt-2 text-sm leading-relaxed text-slate-400">
            The selected files are no longer in this browser session. Your recordings that were already sent keep
            processing on the server: see them in My Calls. Upload a recording to start a new analysis.
          </p>
          <Button className="mt-6" onClick={onDone} variant="secondary">
            <ArrowLeft className="h-4 w-4" />
            Back to upload
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-[0.18em] text-[#a5b4fc]">
            {finished ? "Analysis complete" : "Analysis in progress"}
          </p>
          <h1 className="text-[24px] font-bold tracking-[-0.02em] text-white sm:text-[28px]">
            {finished ? "Your calls are ready" : "Analysing your calls"}
          </h1>
          <p className="mt-1 text-[14px] text-slate-400">
            {finished
              ? `${done.length} analysed${failedCount ? `, ${failedCount} failed` : ""}.`
              : `${files.length} recording${files.length === 1 ? "" : "s"} · you can leave this page, processing continues on the server`}
          </p>
        </div>
        <Button variant="secondary" onClick={handleDone}>
          <ArrowLeft className="h-4 w-4" />
          {finished ? "Back to upload" : "Hide"}
        </Button>
      </div>

      {finished && done.length > 0 && (
        <div className="grid gap-4 sm:grid-cols-3">
          <MetricCard label="Average score" value={averageScore === null ? "—" : `${averageScore}%`} icon={Gauge} tone="border-[#8b85ff]/20 bg-[#7c5cfc]/10 text-[#c7d2fe]" />
          <MetricCard label="Positive calls" value={`${positiveCount}/${done.length}`} icon={Sparkles} tone="border-emerald-400/20 bg-emerald-400/10 text-emerald-300" />
          <MetricCard label="Total duration" value={totalSeconds ? formatDuration(Math.round(totalSeconds)) : "—"} icon={Clock3} tone="border-sky-400/20 bg-sky-400/10 text-sky-300" />
        </div>
      )}

      <section className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-6 backdrop-blur-sm">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-[12px] uppercase tracking-[0.16em] text-slate-500">Overall progress</p>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-4xl font-bold tracking-[-0.03em] text-white">{progress}%</span>
              <span className="text-sm text-slate-400">
                {finished ? "Finished" : stageIndex === 1 ? "Transcribing and analysing" : "Uploading recordings"}
              </span>
            </div>
          </div>
          <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-[#8b85ff]/25 bg-[#7c5cfc]/10">
            {finished ? <CheckCircle2 className="h-5 w-5 text-emerald-300" /> : <Loader2 className="h-5 w-5 animate-spin text-[#a5b4fc]" />}
          </div>
        </div>
        <div className="mt-5 h-2.5 overflow-hidden rounded-full bg-white/[0.06]">
          <div className="h-full rounded-full bg-gradient-to-r from-[#7c5cfc] via-[#6366f1] to-[#22d3ee] transition-[width] duration-300 ease-out" style={{ width: `${progress}%` }} />
        </div>

        <div className="mt-6 space-y-3">
          {files.map((f, i) => {
            const s = states[i] ?? { phase: "queued" as Phase };
            return (
              <div key={`${f.name}-${f.size}-${i}`} className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-4">
                <div className="flex items-center gap-3">
                  <div className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border ${
                    s.phase === "done" ? "border-emerald-400/25 bg-emerald-400/10"
                    : s.phase === "failed" ? "border-rose-400/25 bg-rose-400/10"
                    : s.phase === "queued" ? "border-white/10 bg-white/[0.03]"
                    : "border-[#8b85ff]/25 bg-[#7c5cfc]/10"}`}>
                    {s.phase === "done" ? <Check className="h-4 w-4 text-emerald-300" />
                      : s.phase === "failed" ? <AlertTriangle className="h-4 w-4 text-rose-300" />
                      : s.phase === "queued" ? <FileAudio className="h-4 w-4 text-slate-500" />
                      : s.phase === "uploading" ? <UploadCloud className="h-4 w-4 animate-pulse text-[#a5b4fc]" />
                      : <AudioLines className="h-4 w-4 animate-pulse text-[#a5b4fc]" />}
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-3">
                      <p className="truncate text-sm font-medium text-slate-200">{f.name}</p>
                      <div className="flex shrink-0 items-center gap-3">
                        {s.phase === "done" && s.sentiment && (
                          <span className={`rounded-full border px-2.5 py-1 text-[11px] font-medium capitalize ${sentimentTone(s.sentiment)}`}>{s.sentiment}</span>
                        )}
                        {s.phase === "done" && (
                          <span className="text-sm font-semibold text-white">{typeof s.score === "number" ? `${Math.round(s.score)}%` : "—"}</span>
                        )}
                        {s.phase !== "done" && <span className="text-[11px] text-slate-500">{PHASE_LABEL[s.phase]}</span>}
                      </div>
                    </div>
                    <p className="mt-0.5 text-xs text-slate-500">
                      {formatFileSize(f.size)}
                      {s.phase === "done" && s.duration ? ` · ${formatDuration(Math.round(s.duration))}` : ""}
                      {s.phase === "done" && typeof s.csat === "number" ? ` · Estimated CSAT ${s.csat.toFixed(1)}/5` : ""}
                    </p>
                    {s.message && (
                      <p className={`mt-1 text-xs ${s.phase === "failed" ? "text-rose-300" : "text-slate-400"}`}>{s.message}</p>
                    )}
                    {s.phase === "done" && s.detail && (
                      <div className="mt-4 space-y-3 border-t border-white/[0.05] pt-4">
                        <div className="flex flex-wrap items-center gap-2 text-[11px]">
                          {s.detail.intent && <span className="rounded-full border border-sky-400/20 bg-sky-400/10 px-2.5 py-1 capitalize text-sky-300">{s.detail.intent.replace(/_/g, " ")}</span>}
                          {s.detail.resolution && (
                            <span className={`rounded-full border px-2.5 py-1 capitalize ${s.detail.resolution === "resolved" ? "border-emerald-400/20 bg-emerald-400/10 text-emerald-300" : "border-amber-400/20 bg-amber-400/10 text-amber-300"}`}>
                              {s.detail.resolution}
                            </span>
                          )}
                        </div>
                        {s.detail.summary && <p className="text-[13px] leading-relaxed text-slate-300">{s.detail.summary}</p>}
                        <LocalAudio file={f.file} />
                        <CallKpis kpis={s.detail.kpis} />
                        <Button variant="secondary" onClick={() => setOpenCall(s.callId ?? null)} disabled={s.callId == null}>
                          Listen and see the full analysis
                        </Button>
                      </div>
                    )}
                    {s.phase === "processing" && s.progress && <StepList info={s.progress} receivedAt={s.progressAt} now={now} />}
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {finished && (
          <div className="mt-6">
            <Button onClick={handleDone}>
              <UploadCloud className="h-4 w-4" />
              Upload more calls
            </Button>
          </div>
        )}
      </section>
      {openCall !== null && <CallDetailModal callId={openCall} onClose={() => setOpenCall(null)} />}
    </div>
  );
}
