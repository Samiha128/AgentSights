import {
  Award,
  Calendar,
  Mail,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import { Badge, Modal } from "@/components/ui";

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
  strengths: string[];
  improvements: string[];
  topSkills: { skill: string; score: number }[];
}

interface ReportDetailModalProps {
  report: Report | null;
  onClose: () => void;
}

function scoreTone(score: number): string {
  if (score >= 85) return "text-emerald-300";
  if (score >= 70) return "text-amber-300";
  return "text-rose-300";
}

function TrendIcon({ trend }: { trend: Report["trend"] }) {
  if (trend === "up") {
    return <TrendingUp className="h-4 w-4 text-emerald-300" />;
  }
  if (trend === "down") {
    return <TrendingDown className="h-4 w-4 text-rose-300" />;
  }
  return <span className="h-1 w-4 rounded bg-slate-500" />;
}

function StatCard({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-xl border border-white/[0.06] bg-black/20 p-4">
      <p className="mb-1 text-xs text-slate-500">{label}</p>
      <p className="text-2xl font-bold text-white">{value}</p>
    </div>
  );
}

export default function ReportDetailModal({
  report,
  onClose,
}: ReportDetailModalProps) {
  if (!report) return null;

  return (
    <Modal
      open={!!report}
      onClose={onClose}
      size="xl"
      title={report.agentName}
      description={`${report.type} report · ${report.period}`}
    >
      <div className="space-y-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex min-w-0 items-center gap-4">
            <span className="grid h-16 w-16 shrink-0 place-items-center rounded-2xl border border-[#8b85ff]/20 bg-gradient-to-br from-[#7c5cfc]/25 to-[#22d3ee]/10 text-2xl font-bold text-[#c4b5fd]">
              {report.agentName.charAt(0).toUpperCase()}
            </span>
            <div className="min-w-0">
              <div className="mb-1 flex flex-wrap items-center gap-2">
                <h2 className="truncate text-xl font-semibold text-white">
                  {report.agentName}
                </h2>
                <Badge variant="accent">
                  {report.type.charAt(0).toUpperCase() + report.type.slice(1)} Report
                </Badge>
              </div>
              <p className="flex items-center gap-1.5 text-[13px] text-slate-400">
                <Mail className="h-3.5 w-3.5" />
                {report.agentEmail}
              </p>
              <p className="mt-1 flex items-center gap-1.5 text-[13px] text-slate-500">
                <Calendar className="h-3.5 w-3.5" />
                Period: {report.period} · Generated {report.date}
              </p>
            </div>
          </div>
          <div className="text-left sm:text-right">
            <p className="mb-1 text-xs text-slate-500">Overall Score</p>
            <div className="flex items-center gap-2 sm:justify-end">
              <span className={`text-3xl font-bold ${scoreTone(report.overallScore)}`}>
                {report.overallScore}%
              </span>
              <TrendIcon trend={report.trend} />
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <StatCard label="Total Calls" value={report.totalCalls} />
          <StatCard label="Avg Duration" value={report.avgCallDuration} />
          <StatCard label="Trend" value={report.trend} />
        </div>

        <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-5">
          <h3 className="mb-4 text-sm font-semibold text-white">
            Skills Breakdown
          </h3>
          <div className="space-y-3">
            {report.topSkills.map((skill) => (
              <div key={skill.skill}>
                <div className="mb-1 flex items-center justify-between text-[13px]">
                  <span className="text-slate-400">{skill.skill}</span>
                  <span className={`font-semibold ${scoreTone(skill.score)}`}>
                    {skill.score}%
                  </span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-white/[0.06]">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-[#7c5cfc] to-[#22d3ee]"
                    style={{ width: `${skill.score}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-5">
            <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
              <Award className="h-4 w-4 text-emerald-300" />
              Strengths
            </h3>
            <ul className="space-y-2">
              {report.strengths.map((item, index) => (
                <li
                  key={index}
                  className="flex items-start gap-2 text-[13px] text-slate-400"
                >
                  <span className="text-emerald-300">✓</span>
                  {item}
                </li>
              ))}
            </ul>
          </div>
          <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-5">
            <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
              <TrendingUp className="h-4 w-4 text-[#a5b4fc]" />
              Areas for Improvement
            </h3>
            <ul className="space-y-2">
              {report.improvements.map((item, index) => (
                <li
                  key={index}
                  className="flex items-start gap-2 text-[13px] text-slate-400"
                >
                  <span className="text-[#a5b4fc]">→</span>
                  {item}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </Modal>
  );
}
