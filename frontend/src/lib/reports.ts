import type { Report } from "@/components/reports/agent/ReportListItem";

/* eslint-disable @typescript-eslint/no-explicit-any */

// The report API already returns the flat shape the screens use (see backend reports/serializers.py), so these mappers
// only fill defaults: the LIST endpoint sends headline numbers only, the DETAIL endpoint sends everything.

export function mapAgentReport(r: any): Report {
  return {
    id: r.id,
    type: r.type,
    period: r.period ?? "",
    date: r.date ? new Date(r.date).toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" }) : "",
    score: r.score ?? 0,
    trend: r.trend ?? "stable",
    totalCalls: r.totalCalls ?? 0,
    avgDuration: r.avgDuration ?? 0,
    strengths: r.strengths ?? [],
    improvements: r.improvements ?? [],
    recommendations: r.recommendations ?? [],
    topSkills: r.topSkills?.length ? r.topSkills : undefined,
    positivePercent: r.positivePercent,
    negativePercent: r.negativePercent,
    neutralPercent: r.neutralPercent,
    topics: r.topics?.length ? r.topics : undefined,
    consistencyScore: r.consistencyScore ?? undefined,
    percentile: r.percentile ?? undefined,
    csatScore: r.csatScore ?? undefined,
    summary: r.summary || undefined,
    executiveSummary: r.executiveSummary || undefined,
    rating: r.rating,
    aiGenerated: r.aiGenerated ?? false,
    resolutionRate: r.resolutionRate ?? undefined,
    resolvedCalls: r.resolvedCalls,
    unresolvedCalls: r.unresolvedCalls,
    sentimentShift: r.sentimentShift,
    avgTalkRatio: r.avgTalkRatio ?? undefined,
    avgLongestSilence: r.avgLongestSilence ?? undefined,
    interruptionsPerCall: r.interruptionsPerCall ?? undefined,
    scoreDistribution: r.scoreDistribution,
    callsToReview: r.callsToReview,
  };
}

export interface TeamReport {
  id: number;
  agentName: string;
  agentEmail: string;
  type: "weekly" | "monthly";
  period: string;
  date: string;
  overallScore: number;
  totalCalls: number;
  avgCallDuration: string;
  trend: "up" | "down" | "stable";
  strengths: string[];
  improvements: string[];
  topSkills: { skill: string; score: number }[];
}

export function mapTeamReport(r: any): TeamReport {
  return {
    id: r.id,
    agentName: r.agentName ?? "Unknown",
    agentEmail: r.agentEmail ?? "",
    type: r.type,
    period: r.period ?? "",
    date: r.date ?? "",
    overallScore: r.overallScore ?? 0,
    totalCalls: r.totalCalls ?? 0,
    avgCallDuration: r.avgCallDuration ?? "0:00",
    trend: r.trend ?? "stable",
    strengths: r.strengths ?? [],
    improvements: r.improvements ?? [],
    topSkills: r.topSkills ?? [],
  };
}
