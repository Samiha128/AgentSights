import {
  Award,
  Calendar,
  Eye,
  Target,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import { Badge, Button } from "@/components/ui";

export interface WeeklyScore {
  week: number;
  label: string;
  start_date: string;
  end_date: string;
  score: number | null;
  calls: number;
  consistency?: number | null;
}

export interface Report {
  id: number;
  type: "weekly" | "monthly";
  period: string;
  date: string;
  score: number;
  trend: "up" | "down" | "stable";
  totalCalls: number;
  avgDuration: number;
  strengths: string[];
  improvements: string[];
  recommendations: string[];
  topSkills?: { skill: string; score: number }[];
  positivePercent?: number;
  negativePercent?: number;
  neutralPercent?: number;
  topics?: { topic: string; count: number }[];
  consistencyScore?: number;
  percentile?: number;
  csatScore?: number;
  summary?: string;
  executiveSummary?: string;
  rating?: string;
  aiGenerated?: boolean;
  weeklyScores?: WeeklyScore[];
  // Business KPIs (null / missing when the period had no data for them, or the report is older than these KPIs)
  resolutionRate?: number | null;
  resolvedCalls?: number;
  unresolvedCalls?: number;
  sentimentShift?: { improved: number; stable: number; worsened: number; tracked: number };
  avgTalkRatio?: number | null;
  avgLongestSilence?: number | null;
  interruptionsPerCall?: number | null;
  scoreDistribution?: { excellent: number; good: number; needsWork: number };
  callsToReview?: { callId: number | null; date: string; score: number | null; reasons: string[] }[];
}

interface ReportListItemProps {
  report: Report;
  onViewDetails: (report: Report) => void;
}

function scoreTone(score: number): string {
  if (score >= 85) return "text-emerald-300";
  if (score >= 70) return "text-amber-300";
  return "text-rose-300";
}

function BulletList({
  title,
  items,
  icon: Icon,
  color,
}: {
  title: string;
  items: string[];
  icon: typeof Award;
  color: string;
}) {
  return (
    <div>
      <h4 className="mb-2 flex items-center gap-2 text-sm font-semibold text-white">
        <Icon className={`h-4 w-4 ${color}`} />
        {title}
      </h4>
      {items.length > 0 ? (
        <ul className="space-y-1.5">
          {items.map((item, index) => (
            <li
              key={index}
              className="flex items-start gap-2 text-[13px] leading-relaxed text-slate-400"
            >
              <span className={`mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full ${color.replace("text-", "bg-")}`} />
              {item}
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-[13px] text-slate-500">None recorded.</p>
      )}
    </div>
  );
}

export default function ReportListItem({
  report,
  onViewDetails,
}: ReportListItemProps) {
  return (
    <article className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-5 backdrop-blur-sm transition-all hover:border-white/[0.12] sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="mb-2 flex flex-wrap items-center gap-3">
            <Badge variant="accent">{report.type.toUpperCase()}</Badge>
            <h3 className="text-lg font-semibold text-white">
              {report.period}
            </h3>
          </div>
          <p className="flex items-center gap-2 text-[13px] text-slate-400">
            <Calendar className="h-3.5 w-3.5" />
            {report.date}
          </p>
        </div>
        <div className="text-right">
          <div className="flex items-center justify-end gap-2">
            <span
              className={`text-[32px] font-bold leading-none ${scoreTone(report.score)}`}
            >
              {report.score}
            </span>
            {report.trend === "up" ? (
              <TrendingUp className="h-5 w-5 text-emerald-300" />
            ) : report.trend === "down" ? (
              <TrendingDown className="h-5 w-5 text-rose-300" />
            ) : (
              <span className="h-1 w-5 rounded bg-slate-500" />
            )}
          </div>
          <p className="mt-1 text-xs text-slate-500">Performance score</p>
        </div>
      </div>

      <div className="mt-5 grid grid-cols-2 gap-3">
        <div className="rounded-xl border border-white/[0.06] bg-black/20 p-4">
          <p className="mb-1 text-xs text-slate-500">Total Calls</p>
          <p className="text-2xl font-bold text-white">{report.totalCalls}</p>
        </div>
        <div className="rounded-xl border border-white/[0.06] bg-black/20 p-4">
          <p className="mb-1 text-xs text-slate-500">Avg Duration</p>
          <p className="text-2xl font-bold text-white">
            {Math.floor(report.avgDuration / 60)}:
            {String(report.avgDuration % 60).padStart(2, "0")}
          </p>
        </div>
      </div>

      <div className="mt-5 grid gap-5 md:grid-cols-2">
        <BulletList
          title="Strengths"
          items={report.strengths}
          icon={Award}
          color="text-emerald-300"
        />
        <BulletList
          title="Areas for Improvement"
          items={report.improvements}
          icon={Target}
          color="text-amber-300"
        />
      </div>

      <div className="mt-5 border-t border-white/[0.06] pt-4">
        <Button variant="secondary" size="sm" onClick={() => onViewDetails(report)}>
          <Eye className="h-4 w-4" />
          View details
        </Button>
      </div>
    </article>
  );
}
