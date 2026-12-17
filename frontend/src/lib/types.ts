// Shapes the UI uses. The API shapes live in `mappers.ts`, where they are converted, so a backend field rename
// touches ONE file instead of every component.

export type Sentiment = "positive" | "neutral" | "negative";
export type CallStatus = "analyzed" | "pending" | "failed";

export interface CallRow {
  id: number;
  agentName: string;
  callDate: string; // ISO string
  duration: number; // seconds
  sentiment: Sentiment | null; // null = not analysed yet
  status: CallStatus;
  score: number | null; // call quality, 0-100
  estimatedCsat: number | null; // 1-5, a rule-based ESTIMATE (not a trained model)
}

export interface RubricItem {
  criterion: string;
  score: number; // 1-5
  evidence: string; // exact quote from the transcript
}

/** Behaviour + sentiment numbers of one call (rule-based, from the pipeline stages). A field is null when its stage was skipped. */
export interface CallKpis {
  trajectory: "improved" | "stable" | "worsened" | null;
  customerStart: number | null; // customer sentiment in the first half of the call, -1 (negative) .. +1 (positive)
  customerEnd: number | null; // same, second half
  talkRatio: number | null; // agent words / customer words
  agentWpm: number | null;
  longestSilence: number | null; // seconds
  silencePercent: number | null;
  agentInterruptions: number | null;
  customerInterruptions: number | null;
}

export interface CallDetail extends CallRow {
  kpis: CallKpis;
  originalFilename: string;
  errorMessage: string;
  summary: string | null;
  intent: string | null;
  resolution: string | null;
  strengths: string[];
  improvements: string[];
  coaching: string[];
  rubric: RubricItem[];
  turns: { role: string; text: string; start?: number; end?: number }[];
}
