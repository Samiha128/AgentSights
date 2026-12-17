import type { CallDetail, CallRow, CallStatus, Sentiment } from "./types";

/* eslint-disable @typescript-eslint/no-explicit-any */

// Backend statuses -> the three the UI knows. "processing" is still waiting from the user's point of view.
const STATUS: Record<string, CallStatus> = {
  completed: "analyzed",
  pending: "pending",
  processing: "pending",
  failed: "failed",
};

const SENTIMENTS = ["positive", "neutral", "negative"];

export function mapCall(c: any): CallRow {
  return {
    id: c.id,
    agentName: c.agent_name || c.agent || "Unknown",
    callDate: c.created_at,
    duration: c.duration_sec ?? 0,
    sentiment: SENTIMENTS.includes(c.sentiment) ? (c.sentiment as Sentiment) : null,
    status: STATUS[c.status] ?? "pending",
    score: c.score ?? null,
    estimatedCsat: c.estimated_csat ?? null,
  };
}

export function mapCallDetail(c: any): CallDetail {
  const stages = c.results?.stages ?? {};
  const llm = stages.llm?.analysis ?? {};
  const sent = stages.sentiment?.summary ?? {};
  const beh = stages.behavioral?.analysis ?? {};
  const num = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);
  const trajectory = ["improved", "stable", "worsened"].includes(sent.trajectory) ? sent.trajectory : null;
  return {
    ...mapCall(c),
    kpis: {
      trajectory,
      customerStart: num(sent.first_half),
      customerEnd: num(sent.second_half),
      talkRatio: num(beh.words_per_minute?.talk_ratio),
      agentWpm: num(beh.words_per_minute?.agent_wpm),
      longestSilence: num(beh.silence_analysis?.longest_silence),
      silencePercent: num(beh.silence_analysis?.silence_percentage),
      agentInterruptions: num(beh.interruption_analysis?.agent_interruptions),
      customerInterruptions: num(beh.interruption_analysis?.customer_interruptions),
    },
    originalFilename: c.original_filename ?? "",
    errorMessage: c.error_message ?? "",
    summary: llm.summary ?? c.summary ?? null,
    intent: llm.intent ?? null,
    resolution: llm.resolution ?? null,
    strengths: llm.strengths ?? [],
    improvements: llm.improvements ?? [],
    coaching: llm.coaching ?? [],
    rubric: llm.rubric ?? [],
    turns: c.results?.transcript?.turns ?? [],
  };
}

/** DRF paginates lists as {count, next, results}; a few endpoints return a bare array. Accept both. */
export function unwrapList<T = any>(data: any): T[] {
  return Array.isArray(data) ? data : (data?.results ?? []);
}

export function formatDuration(seconds: number): string {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

export function errorMessage(err: any, fallback = "Something went wrong. Please try again."): string {
  const data = err?.response?.data;
  if (data?.detail || data?.error) return data.detail || data.error;
  // DRF validation errors look like {"name": ["already exists."], "email": ["..."]}.
  if (data && typeof data === "object") {
    const parts = Object.entries(data).map(([field, msg]) => `${field}: ${Array.isArray(msg) ? msg.join(" ") : String(msg)}`);
    if (parts.length) return parts.join(" | ");
  }
  return err?.response ? fallback : err?.message?.startsWith("Admin users") ? err.message : "Cannot reach the server.";
}
