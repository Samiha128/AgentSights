import {
  Calendar,
  Eye,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import { Badge } from "@/components/ui";

interface Report {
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
}

interface ReportCardProps {
  report: Report;
  onView: () => void;
}

function TrendIcon({ trend }: { trend: Report["trend"] }) {
  if (trend === "up") {
    return <TrendingUp className="h-4 w-4 text-emerald-300" />;
  }
  if (trend === "down") {
    return <TrendingDown className="h-4 w-4 text-rose-300" />;
  }
  return <span className="h-2 w-4 rounded bg-slate-500" />;
}

export default function ReportCard({ report, onView }: ReportCardProps) {
  return (
    <div className="flex flex-col gap-4 rounded-xl border border-white/[0.06] bg-white/[0.02] p-4 transition-all hover:border-white/[0.12] hover:bg-white/[0.04] sm:flex-row sm:items-center sm:justify-between">
      <div className="flex min-w-0 flex-1 items-center gap-4">
        <span className="grid h-12 w-12 shrink-0 place-items-center rounded-full border border-[#8b85ff]/20 bg-gradient-to-br from-[#7c5cfc]/25 to-[#22d3ee]/10 text-base font-bold text-[#c4b5fd]">
          {report.agentName.charAt(0).toUpperCase()}
        </span>
        <div className="min-w-0">
          <div className="mb-1 flex flex-wrap items-center gap-3">
            <p className="font-semibold text-white">{report.agentName}</p>
            <Badge variant={report.type === "weekly" ? "info" : "accent"}>
              {report.type.charAt(0).toUpperCase() + report.type.slice(1)}
            </Badge>
          </div>
          <div className="flex flex-wrap items-center gap-3 text-[13px] text-slate-400">
            <span className="flex items-center gap-1.5">
              <Calendar className="h-3.5 w-3.5" />
              {report.period}
            </span>
            <span className="text-slate-500">Generated {report.date}</span>
          </div>
        </div>
      </div>

      <div className="flex shrink-0 items-center gap-5">
        <div className="text-center">
          <p className="mb-1 text-xs text-slate-500">Score</p>
          <p className="text-xl font-bold text-white">{report.overallScore}%</p>
        </div>
        <div className="text-center">
          <p className="mb-1 text-xs text-slate-500">Calls</p>
          <p className="font-semibold text-white">{report.totalCalls}</p>
        </div>
        <div className="text-center">
          <p className="mb-1 text-xs text-slate-500">Avg Duration</p>
          <p className="text-sm font-medium text-white">
            {report.avgCallDuration}
          </p>
        </div>
        <div className="flex flex-col items-center">
          <p className="mb-1 text-xs text-slate-500">Trend</p>
          <TrendIcon trend={report.trend} />
        </div>
        <button
          type="button"
          onClick={onView}
          aria-label={`View report for ${report.agentName}`}
          className="grid h-9 w-9 place-items-center rounded-lg border border-white/[0.08] bg-white/[0.04] text-slate-400 transition-colors hover:border-[#8b85ff]/30 hover:bg-[#7c5cfc]/10 hover:text-[#c4b5fd]"
        >
          <Eye className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}
