"use client";

import { ArrowDownRight, ArrowUpRight, Minus, Phone, UserRound } from "lucide-react";
import StatusIndicator from "../ui/StatusIndicator";

export interface TeamMember {
  id: number;
  name: string;
  email: string;
  phone: string;
  joinDate: string;
  totalCalls: number;
  avgScore: number;
  avgCallDuration: string;
  trend: "up" | "down" | "stable";
  status: "active" | "on_break" | "offline";
  performanceData: { month: string; score: number }[];
}

export interface TeamMemberListProps {
  members: TeamMember[];
  onMemberClick: (member: TeamMember) => void;
  className?: string;
}

const STATUS_TONE = {
  active: "success",
  on_break: "warning",
  offline: "neutral",
} as const;

const STATUS_LABEL = {
  active: "Active",
  on_break: "On break",
  offline: "Offline",
} as const;

function initials(name: string): string {
  return (
    name
      .split(" ")
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part.charAt(0).toUpperCase())
      .join("") || "?"
  );
}

function Sparkline({ data }: { data: { month: string; score: number }[] }) {
  if (!data.length) {
    return (
      <div className="flex h-10 items-center text-[11px] text-slate-600">
        No performance history
      </div>
    );
  }

  const width = 120;
  const height = 36;
  const pad = 3;
  const scores = data.map((d) => d.score);
  const min = Math.min(...scores);
  const max = Math.max(...scores);
  const span = max - min || 1;

  const points = data.map((d, i) => {
    const x =
      data.length === 1
        ? width / 2
        : pad + (i / (data.length - 1)) * (width - pad * 2);
    const y = height - pad - ((d.score - min) / span) * (height - pad * 2);
    return `${x},${y}`;
  });

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className="h-10 w-full"
      role="img"
      aria-label="Performance trend"
      preserveAspectRatio="none"
    >
      <polyline
        points={points.join(" ")}
        fill="none"
        stroke="url(#sparkline-gradient)"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        vectorEffect="non-scaling-stroke"
      />
      <defs>
        <linearGradient id="sparkline-gradient" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor="#7c5cfc" />
          <stop offset="100%" stopColor="#22d3ee" />
        </linearGradient>
      </defs>
    </svg>
  );
}

function TrendIcon({ trend }: { trend: TeamMember["trend"] }) {
  if (trend === "up") {
    return (
      <span className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-300">
        <ArrowUpRight className="h-3.5 w-3.5" /> Improving
      </span>
    );
  }
  if (trend === "down") {
    return (
      <span className="inline-flex items-center gap-1 text-[11px] font-medium text-rose-300">
        <ArrowDownRight className="h-3.5 w-3.5" /> Declining
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-400">
      <Minus className="h-3.5 w-3.5" /> Stable
    </span>
  );
}

export default function TeamMemberList({
  members,
  onMemberClick,
  className = "",
}: TeamMemberListProps) {
  if (!members.length) {
    return (
      <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-white/10 bg-white/[0.02] px-6 py-16 text-center">
        <span className="grid h-12 w-12 place-items-center rounded-full bg-white/[0.04] text-slate-500">
          <UserRound className="h-6 w-6" />
        </span>
        <p className="mt-3 text-[14px] font-semibold text-white">
          No team members found
        </p>
        <p className="mt-1 max-w-sm text-[13px] text-slate-500">
          Try adjusting your search, or check back once your team has been
          assigned.
        </p>
      </div>
    );
  }

  return (
    <div
      className={`grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3 ${className}`}
    >
      {members.map((member) => (
        <button
          key={member.id}
          type="button"
          onClick={() => onMemberClick(member)}
          className="group flex flex-col rounded-2xl border border-white/[0.07] bg-white/[0.03] p-5 text-left backdrop-blur-sm transition-all duration-200 hover:-translate-y-0.5 hover:border-white/[0.14] hover:bg-white/[0.05] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#a5b4fc]/70 focus-visible:ring-offset-2 focus-visible:ring-offset-[#070B1A]"
        >
          <div className="flex items-start justify-between gap-3">
            <div className="flex min-w-0 items-center gap-3">
              <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-[#7c5cfc]/30 to-[#3b82f6]/20 text-[13px] font-semibold text-[#dcd7ff] ring-1 ring-white/10">
                {initials(member.name)}
              </span>
              <div className="min-w-0">
                <p className="truncate text-[14px] font-semibold text-white">
                  {member.name}
                </p>
                <p className="truncate text-[12px] text-slate-500">
                  {member.email}
                </p>
              </div>
            </div>
            <StatusIndicator
              tone={STATUS_TONE[member.status] ?? "neutral"}
              label={STATUS_LABEL[member.status] ?? "Offline"}
            />
          </div>

          <div className="mt-4 grid grid-cols-3 gap-2 rounded-xl border border-white/[0.06] bg-black/20 px-3 py-2.5">
            <div>
              <p className="text-[10.5px] uppercase tracking-wide text-slate-500">
                Calls
              </p>
              <p className="mt-0.5 text-[14px] font-semibold text-white">
                {member.totalCalls}
              </p>
            </div>
            <div>
              <p className="text-[10.5px] uppercase tracking-wide text-slate-500">
                Score
              </p>
              <p className="mt-0.5 text-[14px] font-semibold text-white">
                {member.avgScore}
                <span className="text-[10px] font-normal text-slate-500">
                  /100
                </span>
              </p>
            </div>
            <div>
              <p className="text-[10.5px] uppercase tracking-wide text-slate-500">
                Avg time
              </p>
              <p className="mt-0.5 text-[14px] font-semibold text-white">
                {member.avgCallDuration}
              </p>
            </div>
          </div>

          <div className="mt-3">
            <Sparkline data={member.performanceData} />
          </div>

          <div className="mt-2 flex items-center justify-between">
            <TrendIcon trend={member.trend} />
            <span className="inline-flex items-center gap-1 text-[11px] text-slate-500 transition-colors group-hover:text-slate-300">
              <Phone className="h-3.5 w-3.5" />
              View details
            </span>
          </div>
        </button>
      ))}
    </div>
  );
}
