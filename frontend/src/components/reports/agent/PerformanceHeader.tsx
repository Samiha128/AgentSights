import { TrendingDown, TrendingUp } from "lucide-react";
import { PageHeader } from "@/components/ui";

interface PerformanceHeaderProps {
  latestScore: number;
  avgScore: number;
  totalReports: number;
  scoreTrend: number;
}

function Metric({
  label,
  value,
  accent,
}: {
  label: string;
  value: string | number;
  accent: string;
}) {
  return (
    <div className="rounded-xl border border-white/[0.06] bg-black/20 p-4">
      <p className="mb-1 text-[12px] text-slate-500">{label}</p>
      <p className={`text-[28px] font-bold leading-tight ${accent}`}>{value}</p>
    </div>
  );
}

export default function PerformanceHeader({
  latestScore,
  avgScore,
  totalReports,
  scoreTrend,
}: PerformanceHeaderProps) {
  return (
    <section className="space-y-5 rounded-2xl border border-white/[0.07] bg-white/[0.03] p-6 backdrop-blur-sm sm:p-8">
      <PageHeader
        eyebrow="Performance"
        title="My Performance Reports"
        subtitle="Track your progress and identify areas for improvement"
      />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Metric label="Current Score" value={latestScore} accent="text-white" />
        <Metric
          label="Average Score"
          value={Math.round(avgScore)}
          accent="text-white"
        />
        <Metric label="Total Reports" value={totalReports} accent="text-white" />
        <div className="rounded-xl border border-white/[0.06] bg-black/20 p-4">
          <p className="mb-1 text-[12px] text-slate-500">Trend</p>
          <div className="flex items-center gap-2">
            <p
              className={`text-[28px] font-bold leading-tight ${
                scoreTrend > 0
                  ? "text-emerald-300"
                  : scoreTrend < 0
                    ? "text-rose-300"
                    : "text-white"
              }`}
            >
              {scoreTrend > 0 ? "+" : ""}
              {scoreTrend}
            </p>
            {scoreTrend > 0 ? (
              <TrendingUp className="h-5 w-5 text-emerald-300" />
            ) : scoreTrend < 0 ? (
              <TrendingDown className="h-5 w-5 text-rose-300" />
            ) : null}
          </div>
        </div>
      </div>
    </section>
  );
}
