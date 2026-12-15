"use client";

import { useState, useEffect } from "react";
import { FileText } from "lucide-react";
import { PageHeader, SearchInput, StatsCard } from "@/components/ui";
import { ReportCard, ReportDetailModal } from "@/components/reports";
import { callsApi, reportsApi, usersApi } from "@/lib/api";
import { mapTeamReport, type TeamReport as Report } from "@/lib/reports";
import { errorMessage } from "@/lib/mappers";
import { Button } from "@/components/ui";
import ErrorPanel from "@/components/ui/ErrorPanel";

export default function TeamReports() {
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedReport, setSelectedReport] = useState<Report | null>(null);
  const [reports, setReports] = useState<Report[]>([]);
  const [callsAvgScore, setCallsAvgScore] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [error, setError] = useState("");
  const [progress, setProgress] = useState("");

  const fetchReports = async () => {
    try {
      setLoading(true);
      setError("");
      const [list, stats] = await Promise.all([reportsApi.listVisible(), callsApi.getStats()]);
      setReports(list.map(mapTeamReport));
      setCallsAvgScore(stats.avg_score); // fallback when no report exists yet
    } catch (err) {
      setError(errorMessage(err, "Could not load the reports."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReports();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // One request per agent, one after the other: each may call the LLM, and a burst would hit the provider's rate limit.
  const generateForTeam = async () => {
    setError("");
    try {
      const team = (await usersApi.listSubordinates()) as { id: number; first_name: string; username: string }[];
      for (let i = 0; i < team.length; i++) {
        setProgress(`Generating ${i + 1} of ${team.length}…`);
        await reportsApi.generateReport(team[i].id, "week");
      }
      await fetchReports();
    } catch (err) {
      setError(errorMessage(err, "Could not generate the team reports."));
    } finally {
      setProgress("");
    }
  };

  // Fetch full report detail (with all fields) when user clicks View
  const handleViewReport = async (reportId: number) => {
    try {
      setLoadingDetail(true);
      const response = await reportsApi.getReportDetail(reportId);
      setSelectedReport(mapTeamReport(response.data));
    } catch (error) {
      console.error("Failed to fetch report detail:", error);
      // Fallback to list data
      const fallback = reports.find((r) => r.id === reportId) || null;
      setSelectedReport(fallback);
    } finally {
      setLoadingDetail(false);
    }
  };

  const filteredReports = reports.filter((report) => {
    const matchesSearch =
      report.agentName.toLowerCase().includes(searchQuery.toLowerCase()) ||
      report.agentEmail.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesSearch;
  });

  if (error && reports.length === 0) return <ErrorPanel message={error} onRetry={fetchReports} />;

  if (loading) {
    return (
      <div className="space-y-6" aria-busy="true" aria-label="Loading reports">
        <div className="h-9 w-56 animate-pulse rounded-lg bg-white/[0.05]" />
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
          <div className="h-[150px] animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]" />
          <div className="h-[150px] animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]" />
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Team Reports"
        subtitle="View and analyze your team's performance reports"
        action={
          <Button size="sm" loading={progress !== ""} disabled={progress !== ""} onClick={generateForTeam}>
            {progress || "Generate weekly reports"}
          </Button>
        }
      />

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <StatsCard
          icon={FileText}
          accent="violet"
          label="Total Reports"
          value={reports.length}
        />
        <StatsCard
          icon={FileText}
          accent="cyan"
          label="Avg Team Score"
          value={(() => {
            if (reports.length > 0) {
              const avg = Math.round(
                reports.reduce((sum, r) => sum + r.overallScore, 0) /
                  reports.length,
              );
              return `${avg}%`;
            }
            if (callsAvgScore != null) return `${callsAvgScore}%`;
            return "N/A";
          })()}
        />
      </div>

      <div className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-4 backdrop-blur-sm">
        <SearchInput
          value={searchQuery}
          onChange={setSearchQuery}
          placeholder="Search reports by agent..."
          className="w-full md:max-w-md"
          aria-label="Search reports"
        />
      </div>

      <section className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-5 backdrop-blur-sm sm:p-6">
        <h2 className="mb-5 flex items-center gap-2 text-[15px] font-semibold text-white">
          <FileText className="h-4 w-4 text-[#a5b4fc]" />
          Reports ({filteredReports.length})
        </h2>

        {loadingDetail && (
          <p className="py-4 text-center text-sm text-slate-400">
            Loading report details...
          </p>
        )}

        <div className="space-y-3">
          {filteredReports.map((report) => (
            <ReportCard
              key={report.id}
              report={report}
              onView={() => handleViewReport(report.id)}
            />
          ))}
        </div>
      </section>

      <ReportDetailModal
        report={selectedReport}
        onClose={() => setSelectedReport(null)}
      />
    </div>
  );
}