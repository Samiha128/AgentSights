"use client";

import { ComponentType, useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowLeft,
  AudioLines,
  BrainCircuit,
  Check,
  CheckCircle2,
  Clock3,
  FileAudio,
  FileText,
  Gauge,
  Loader2,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import { Button } from "@/components/ui";
import { useAnalysisStore } from "@/store/analysisStore";
import { finishAnalysis, startAnalysis } from "@/lib/activeAnalysis";

const ANALYSIS_DURATION_MS = 180;

const STAGES = [
  {
    label: "Uploading recordings",
    detail: "Preparing audio for processing",
    icon: UploadCloud,
    at: 0,
  },
  {
    label: "Transcribing audio",
    detail: "Converting speech to text",
    icon: AudioLines,
    at: 25,
  },
  {
    label: "Analyzing conversations",
    detail: "Scoring sentiment and behavior",
    icon: BrainCircuit,
    at: 60,
  },
  {
    label: "Generating reports",
    detail: "Assembling coaching insights",
    icon: FileText,
    at: 85,
  },
] as const;

interface AnalysisProgressProps {
  onDone: () => void;
}

interface MockResult {
  score: number;
  sentiment: string;
  duration: string;
  tone: string;
}

function formatFileSize(bytes: number): string {
  if (bytes === 0) return "0 Bytes";
  const k = 1024;
  const sizes = ["Bytes", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${Math.round((bytes / Math.pow(k, i)) * 100) / 100} ${sizes[i]}`;
}

function mockResult(file: { name: string; size: number }, index: number): MockResult {
  const seed = file.name.length * 13 + (file.size % 997) + index * 7;
  const score = 74 + (seed % 23);
  const sentiment =
    score >= 88 ? "Positive" : score >= 80 ? "Neutral" : "Needs attention";
  const minutes = 3 + (seed % 9);
  const seconds = (seed * 7) % 60;
  const tone =
    sentiment === "Positive"
      ? "border-emerald-400/20 bg-emerald-400/10 text-emerald-300"
      : sentiment === "Neutral"
        ? "border-sky-400/20 bg-sky-400/10 text-sky-300"
        : "border-amber-400/20 bg-amber-400/10 text-amber-300";

  return {
    score,
    sentiment,
    duration: `${minutes}:${String(seconds).padStart(2, "0")}`,
    tone,
  };
}

interface MetricCardProps {
  label: string;
  value: string;
  icon: ComponentType<{ className?: string }>;
  tone: string;
}

function MetricCard({ label, value, icon: Icon, tone }: MetricCardProps) {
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

export default function AnalysisProgress({ onDone }: AnalysisProgressProps) {
  const { files, summarizationModel, clearFiles } = useAnalysisStore();
  const [progress, setProgress] = useState(0);
  const [finished, setFinished] = useState(false);
  const progressRef = useRef(0);
  const hasFiles = files.length > 0;

  useEffect(() => {
    if (!hasFiles) {
      finishAnalysis();
      return;
    }

    startAnalysis();
    const interval = setInterval(() => {
      progressRef.current = Math.min(
        progressRef.current + 1.4 + Math.random() * 2.2,
        100,
      );
      setProgress(progressRef.current);

      if (progressRef.current >= 100) {
        clearInterval(interval);
        setFinished(true);
        finishAnalysis();
      }
    }, ANALYSIS_DURATION_MS);

    return () => clearInterval(interval);
  }, [hasFiles]);

  const results = useMemo(
    () => files.map((file, index) => ({ ...mockResult(file, index), file })),
    [files],
  );

  const averageScore = useMemo(() => {
    if (results.length === 0) return 0;
    return Math.round(
      results.reduce((sum, result) => sum + result.score, 0) / results.length,
    );
  }, [results]);

  const positiveCount = results.filter(
    (result) => result.sentiment === "Positive",
  ).length;

  const totalDuration = useMemo(() => {
    const totalSeconds = results.reduce((sum, result) => {
      const [minutes, seconds] = result.duration.split(":").map(Number);
      return sum + minutes * 60 + seconds;
    }, 0);
    const minutes = Math.floor(totalSeconds / 60);
    return `${minutes}:${String(totalSeconds % 60).padStart(2, "0")}`;
  }, [results]);

  const stageIndex =
    progress >= 100
      ? STAGES.length
      : Math.max(0, STAGES.filter((stage) => progress >= stage.at).length - 1);

  const modelLabel =
    summarizationModel === "gpt4" ? "OpenAI GPT-4" : "Local AI";

  const handleDone = () => {
    finishAnalysis();
    clearFiles();
    onDone();
  };

  const fileRows = files.map((file, index) => {
    const start = (index / files.length) * 100;
    const end = ((index + 1) / files.length) * 100;
    const localProgress = Math.min(
      100,
      Math.max(0, ((progress - start) / (end - start)) * 100),
    );
    const status =
      progress >= end ? "done" : progress > start ? "active" : "queued";
    return { file, index, localProgress, status };
  });

  if (!hasFiles) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <div className="w-full max-w-lg rounded-2xl border border-white/[0.08] bg-white/[0.03] p-8 text-center backdrop-blur-sm">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl border border-white/10 bg-white/[0.04]">
            <FileAudio className="h-6 w-6 text-slate-400" />
          </div>
          <h2 className="text-lg font-semibold text-white">No active analysis</h2>
          <p className="mt-2 text-sm leading-relaxed text-slate-400">
            The uploaded files are no longer available in this session. Upload a
            recording to start a new analysis.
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
            {finished ? "Your calls are ready" : "Analyzing your calls"}
          </h1>
          <p className="mt-1 text-[14px] text-slate-400">
            {finished
              ? "Mock results were generated locally — no audio left your browser."
              : `${files.length} recording${files.length === 1 ? "" : "s"} · ${modelLabel}`}
          </p>
        </div>
        <Button variant="secondary" onClick={handleDone}>
          <ArrowLeft className="h-4 w-4" />
          {finished ? "Back to upload" : "Cancel"}
        </Button>
      </div>

      {finished ? (
        <>
          <section className="relative overflow-hidden rounded-2xl border border-emerald-400/20 bg-gradient-to-br from-emerald-500/[0.12] via-white/[0.03] to-transparent p-6">
            <div className="pointer-events-none absolute -right-10 -top-10 h-40 w-40 rounded-full bg-emerald-400/10 blur-3xl" />
            <div className="relative flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-start gap-4">
                <div className="flex h-12 w-12 items-center justify-center rounded-2xl border border-emerald-400/30 bg-emerald-400/10">
                  <CheckCircle2 className="h-6 w-6 text-emerald-300" />
                </div>
                <div>
                  <h2 className="text-lg font-semibold text-white">
                    Analysis complete
                  </h2>
                  <p className="mt-1 text-sm text-slate-400">
                    {files.length} recording
                    {files.length === 1 ? "" : "s"} processed with {modelLabel}.
                    These are demo results.
                  </p>
                </div>
              </div>
              <Button onClick={handleDone}>
                <UploadCloud className="h-4 w-4" />
                Upload more calls
              </Button>
            </div>
          </section>

          <div className="grid gap-4 sm:grid-cols-3">
            <MetricCard
              label="Average score"
              value={`${averageScore}%`}
              icon={Gauge}
              tone="border-[#8b85ff]/20 bg-[#7c5cfc]/10 text-[#c7d2fe]"
            />
            <MetricCard
              label="Positive calls"
              value={`${positiveCount}/${files.length}`}
              icon={Sparkles}
              tone="border-emerald-400/20 bg-emerald-400/10 text-emerald-300"
            />
            <MetricCard
              label="Total duration"
              value={totalDuration}
              icon={Clock3}
              tone="border-sky-400/20 bg-sky-400/10 text-sky-300"
            />
          </div>

          <section className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-6 backdrop-blur-sm">
            <h3 className="text-sm font-semibold text-white">
              Mock analysis results
            </h3>
            <p className="mt-1 text-xs text-slate-500">
              Generated locally from the selected files — no backend calls.
            </p>
            <div className="mt-5 space-y-3">
              {results.map(({ file, score, sentiment, duration, tone }, index) => (
                <div
                  key={`${file.name}-${file.size}-${index}`}
                  className="flex flex-col gap-3 rounded-xl border border-white/[0.06] bg-white/[0.02] p-4 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-emerald-400/25 bg-emerald-400/10">
                      <Check className="h-4 w-4 text-emerald-300" />
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-slate-200">
                        {file.name}
                      </p>
                      <p className="mt-0.5 text-xs text-slate-500">
                        {formatFileSize(file.size)} · {duration}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3 sm:justify-end">
                    <span
                      className={`rounded-full border px-2.5 py-1 text-[11px] font-medium ${tone}`}
                    >
                      {sentiment}
                    </span>
                    <span className="text-sm font-semibold text-white">
                      {score}%
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </section>
        </>
      ) : (
        <div className="grid gap-6 lg:grid-cols-[1.55fr_1fr]">
          <section className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-6 backdrop-blur-sm">
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-[12px] uppercase tracking-[0.16em] text-slate-500">
                  Overall progress
                </p>
                <div className="mt-2 flex items-baseline gap-2">
                  <span className="text-4xl font-bold tracking-[-0.03em] text-white">
                    {Math.round(progress)}%
                  </span>
                  <span className="text-sm text-slate-400">
                    {STAGES[stageIndex]?.label ?? "Finalizing"}
                  </span>
                </div>
              </div>
              <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-[#8b85ff]/25 bg-[#7c5cfc]/10">
                <Loader2 className="h-5 w-5 animate-spin text-[#a5b4fc]" />
              </div>
            </div>

            <div className="mt-5 h-2.5 overflow-hidden rounded-full bg-white/[0.06]">
              <div
                className="h-full rounded-full bg-gradient-to-r from-[#7c5cfc] via-[#6366f1] to-[#22d3ee] transition-[width] duration-300 ease-out"
                style={{ width: `${progress}%` }}
              />
            </div>

            <div className="mt-6 space-y-3">
              {fileRows.map(({ file, localProgress, status }, index) => (
                <div
                  key={`${file.name}-${file.size}-${index}`}
                  className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-4"
                >
                  <div className="flex items-center gap-3">
                    <div
                      className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border ${
                        status === "done"
                          ? "border-emerald-400/25 bg-emerald-400/10"
                          : status === "active"
                            ? "border-[#8b85ff]/25 bg-[#7c5cfc]/10"
                            : "border-white/10 bg-white/[0.03]"
                      }`}
                    >
                      {status === "done" ? (
                        <Check className="h-4 w-4 text-emerald-300" />
                      ) : status === "active" ? (
                        <Loader2 className="h-4 w-4 animate-spin text-[#a5b4fc]" />
                      ) : (
                        <FileAudio className="h-4 w-4 text-slate-500" />
                      )}
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center justify-between gap-3">
                        <p className="truncate text-sm font-medium text-slate-200">
                          {file.name}
                        </p>
                        <span className="shrink-0 text-[11px] text-slate-500">
                          {status === "done"
                            ? "Done"
                            : status === "active"
                              ? `${Math.round(localProgress)}%`
                              : "Queued"}
                        </span>
                      </div>
                      <div className="mt-2 flex items-center gap-2">
                        <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-white/[0.06]">
                          <div
                            className={`h-full rounded-full transition-all duration-300 ${
                              status === "done"
                                ? "bg-emerald-400/70"
                                : "bg-gradient-to-r from-[#7c5cfc] to-[#22d3ee]"
                            }`}
                            style={{
                              width: `${status === "done" ? 100 : localProgress}%`,
                            }}
                          />
                        </div>
                        <span className="shrink-0 text-[11px] text-slate-500">
                          {formatFileSize(file.size)}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </section>

          <aside className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-6 backdrop-blur-sm">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-[#a5b4fc]" />
              <h3 className="text-sm font-semibold text-white">
                Analysis pipeline
              </h3>
            </div>
            <p className="mt-1 text-xs text-slate-500">
              Frontend simulation · no data leaves your browser
            </p>

            <div className="mt-6 space-y-1">
              {STAGES.map((stage, index) => {
                const complete = stageIndex > index;
                const active = stageIndex === index && progress < 100;
                const Icon = stage.icon;
                return (
                  <div
                    key={stage.label}
                    className="relative flex gap-3 pb-5 last:pb-0"
                  >
                    {index < STAGES.length - 1 && (
                      <span
                        className={`absolute left-[15px] top-8 h-full w-px ${
                          complete ? "bg-emerald-400/30" : "bg-white/[0.07]"
                        }`}
                      />
                    )}
                    <div
                      className={`relative z-10 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border ${
                        complete
                          ? "border-emerald-400/30 bg-emerald-400/10"
                          : active
                            ? "border-[#8b85ff]/30 bg-[#7c5cfc]/10"
                            : "border-white/10 bg-white/[0.03]"
                      }`}
                    >
                      {complete ? (
                        <Check className="h-3.5 w-3.5 text-emerald-300" />
                      ) : active ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin text-[#a5b4fc]" />
                      ) : (
                        <Icon className="h-3.5 w-3.5 text-slate-500" />
                      )}
                    </div>
                    <div className="pt-0.5">
                      <p
                        className={`text-sm font-medium ${
                          complete || active ? "text-slate-200" : "text-slate-500"
                        }`}
                      >
                        {stage.label}
                      </p>
                      <p className="mt-0.5 text-xs text-slate-500">
                        {stage.detail}
                      </p>
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="mt-4 rounded-xl border border-white/[0.06] bg-white/[0.02] p-3">
              <p className="text-[11px] uppercase tracking-[0.14em] text-slate-500">
                Summarization model
              </p>
              <p className="mt-1 text-sm font-medium text-slate-200">
                {modelLabel}
              </p>
            </div>
          </aside>
        </div>
      )}
    </div>
  );
}
