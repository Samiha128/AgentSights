"use client";

import { useState, useEffect } from "react";
import PerformanceHeader from "./agent/PerformanceHeader";
import ReportFilters from "./agent/ReportFilters";
import ReportListItem, { Report } from "./agent/ReportListItem";
import ReportDetailModal from "./agent/ReportDetailModal";
import EmptyState from "./agent/EmptyState";
import { reportsApi } from "@/lib/api";
import { mapAgentReport } from "@/lib/reports";
import { errorMessage } from "@/lib/mappers";
import { useAuthStore } from "@/store/authStore";
import { Button } from "@/components/ui";
import ErrorPanel from "@/components/ui/ErrorPanel";

export default function AgentReports() {
  const [filter, setFilter] = useState<"all" | "weekly" | "monthly">("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedReport, setSelectedReport] = useState<Report | null>(null);
  const { user } = useAuthStore();
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [generating, setGenerating] = useState<"week" | "month" | null>(null);
  const [generateError, setGenerateError] = useState("");

  const fetchReports = async () => {
    try {
      setLoading(true);
      setError("");
      setReports((await reportsApi.listMy()).map(mapAgentReport));
    } catch (err) {
      setError(errorMessage(err, "Could not load your reports."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReports();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Builds the report of the last 7 / 30 days from the agent's analysed calls (takes a few seconds when an LLM writes the summary).
  const handleGenerate = async (type: "week" | "month") => {
    if (!user) return;
    setGenerating(type);
    setGenerateError("");
    try {
      const { data } = await reportsApi.generateReport(user.id, type);
      await fetchReports();
      setSelectedReport(mapAgentReport(data));
    } catch (err) {
      setGenerateError(errorMessage(err, "Could not generate the report."));
    } finally {
      setGenerating(null);
    }
  };

  const handleViewDetails = async (report: Report) => {
    try {
      const response = await reportsApi.getReportDetail(report.id);
      setSelectedReport(mapAgentReport(response.data));
    } catch {
      setSelectedReport(report); // the list already has the headline numbers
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

  if (error) return <ErrorPanel message={error} onRetry={fetchReports} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-end gap-3">
        {generateError && <p className="text-[13px] text-rose-300" role="alert">{generateError}</p>}
        <Button variant="secondary" size="sm" loading={generating === "week"} disabled={generating !== null} onClick={() => handleGenerate("week")}>
          Generate weekly report
        </Button>
        <Button size="sm" loading={generating === "month"} disabled={generating !== null} onClick={() => handleGenerate("month")}>
          Generate monthly report
        </Button>
      </div>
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