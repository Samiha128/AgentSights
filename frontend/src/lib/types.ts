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

export interface CallDetail extends CallRow {
  originalFilename: string;
  errorMessage: string;
  summary: string | null;
  intent: string | null;
  resolution: string | null;
  strengths: string[];
  improvements: string[];
  coaching: string[];
  rubric: RubricItem[];
  turns: { role: string; text: string }[];
}
