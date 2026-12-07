"use client";

import { useState, useEffect } from "react";
import PerformanceHeader from "./agent/PerformanceHeader";
import ReportFilters from "./agent/ReportFilters";
import ReportListItem, { Report } from "./agent/ReportListItem";
import ReportDetailModal from "./agent/ReportDetailModal";
import EmptyState from "./agent/EmptyState";
import { reportsApi } from "@/lib/api";
import { DEMO_AGENT_REPORTS } from "@/lib/demoData";
import { Badge } from "@/components/ui";

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function mapReport(r: any): Report {
  const fmt = (d: string) =>
    d
      ? new Date(d).toLocaleDateString("en-US", {
          month: "short",
          day: "numeric",
          year: "numeric",
        })
      : "";
  const start = fmt(r.start_date);
  const end = fmt(r.end_date);

  const positivePercent = r.positive_calls_percentage ?? 0;
  const negativePercent = r.negative_calls_percentage ?? 0;
  const neutralPercent = Math.max(0, 100 - positivePercent - negativePercent);

  // Build topics array from most_common_topics dict
  const topics: { topic: string; count: number }[] = r.most_common_topics
    ? Object.entries(r.most_common_topics as Record<string, number>)
        .map(([topic, count]) => ({ topic, count }))
        .sort((a, b) => b.count - a.count)
        .slice(0, 5)
    : [];

  // Weekly scores for monthly trend chart
  const weeklyScores = r.weekly_analysis?.weekly_scores ?? undefined;

  return {
    id: r.id,
    type: (r.report_type as "weekly" | "monthly") || "weekly",
    period: start && end ? `${start} – ${end}` : start || end,
    date: r.generated_at
      ? new Date(r.generated_at).toLocaleDateString("en-US", {
          year: "numeric",
          month: "short",
          day: "numeric",
        })
      : "",
    score: Math.round((r.average_behavioral_score ?? 0) * 100),
    trend:
      r.behavioral_trend === "improving"
        ? "up"
        : r.behavioral_trend === "declining"
          ? "down"
          : "stable",
    totalCalls: r.total_calls ?? 0,
    avgDuration: r.average_call_duration ?? 0,
    strengths: Array.isArray(r.strengths) ? r.strengths : [],
    improvements: Array.isArray(r.weaknesses) ? r.weaknesses : [],
    recommendations: Array.isArray(r.recommendations) ? r.recommendations : [],
    topSkills:
      r.empathy_score != null || r.professionalism_score != null
        ? [
            {
              skill: "Empathy",
              score: Math.round((r.empathy_score ?? 0) * 100),
            },
            {
              skill: "Professionalism",
              score: Math.round((r.professionalism_score ?? 0) * 100),
            },
            {
              skill: "Problem Solving",
              score: Math.round((r.problem_solving_score ?? 0) * 100),
            },
          ]
        : undefined,
    positivePercent: Math.round(positivePercent),
    negativePercent: Math.round(negativePercent),
    neutralPercent: Math.round(neutralPercent),
    topics: topics.length > 0 ? topics : undefined,
    consistencyScore: r.performance_consistency_score ?? undefined,
    percentile: r.percentile_score ?? undefined,
    csatScore: r.average_csat_score ?? undefined,
    summary: r.summary || undefined,
    executiveSummary: r.executive_summary || undefined,
    rating: r.overall_rating ?? undefined,
    aiGenerated: r.ai_generated ?? false,
    weeklyScores,
  };
}

export default function AgentReports() {
  const [filter, setFilter] = useState<"all" | "weekly" | "monthly">("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedReport, setSelectedReport] = useState<Report | null>(null);
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);
  const [isDemo, setIsDemo] = useState(false);

  const fetchReports = async () => {
    try {
      setLoading(true);
      const response = await reportsApi.getMyReports();
      const rawData = response.data;
      const reportsArray = Array.isArray(rawData)
        ? rawData
        : rawData?.reports || [];
      setReports(reportsArray.map(mapReport));
      setIsDemo(false);
    } catch (error) {
      console.error("Failed to fetch reports:", error);
      setReports(DEMO_AGENT_REPORTS as Report[]);
      setIsDemo(true);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReports();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleViewDetails = async (report: Report) => {
    try {
      const response = await reportsApi.getReportDetail(report.id);
      setSelectedReport(mapReport(response.data));
    } catch {
      // Fall back to list-serializer data if detail fetch fails
      setSelectedReport(report);
    }
  };

  const filteredReports = reports.filter((report) => {
    if (filter !== "all" && report.type !== filter) return false;
    if (
      searchQuery &&
      !report.period.toLowerCase().includes(searchQuery.toLowerCase())
    ) {
      return false;
    }
    return true;
  });

  const avgScore =
    reports.length > 0
      ? Math.round(
          reports.reduce((acc, r) => acc + r.score, 0) / reports.length,
        )
      : 0;
  const latestScore = reports.length > 0 ? reports[0].score : 0;
  const scoreTrend = reports.length > 1 ? latestScore - reports[1].score : 0;

  if (loading) {
    return (
      <div className="space-y-6" aria-busy="true" aria-label="Loading reports">
        <div className="h-[220px] animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]" />
        <div className="h-20 animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]" />
        <div className="h-[300px] animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {isDemo && (
        <div className="flex justify-end">
          <Badge variant="warning">Demo data</Badge>
        </div>
      )}
      <PerformanceHeader
        latestScore={latestScore}
        avgScore={avgScore}
        totalReports={reports.length}
        scoreTrend={scoreTrend}
      />

      <ReportFilters
        filter={filter}
        setFilter={setFilter}
        searchQuery={searchQuery}
        setSearchQuery={setSearchQuery}
      />

      <div className="space-y-4">
        {filteredReports.map((report) => (
          <ReportListItem
            key={report.id}
            report={report}
            onViewDetails={handleViewDetails}
          />
        ))}
      </div>

      {selectedReport && (
        <ReportDetailModal
          report={selectedReport}
          onClose={() => setSelectedReport(null)}
        />
      )}

      {filteredReports.length === 0 && <EmptyState />}
    </div>
  );
}