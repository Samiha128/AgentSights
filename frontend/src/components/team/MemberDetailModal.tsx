"use client";

import { CalendarDays, Clock, Mail, Phone, UserRound } from "lucide-react";
import Modal from "../ui/Modal";
import Badge from "../ui/Badge";
import StatusIndicator from "../ui/StatusIndicator";
import type { TeamMember } from "./TeamMemberList";

export interface CallItem {
  id: number;
  agent: number;
  agent_name: string;
  call_date: string;
  duration: number | null;
  behavioral_score: number | null;
  created_at: string;
}

export interface MemberDetailModalProps {
  member: TeamMember | null;
  agentCalls: CallItem[];
  onClose: () => void;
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

function formatDuration(seconds: number | null | undefined): string {
  if (!seconds || seconds <= 0) return "0:00";
  const m = Math.floor(seconds / 60);
  const s = Math.round(seconds % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

function formatDate(value: string): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

function scoreTone(score: number | null): "success" | "info" | "warning" | "danger" | "neutral" {
  if (score == null) return "neutral";
  if (score >= 85) return "success";
  if (score >= 70) return "info";
  if (score >= 55) return "warning";
  return "danger";
}

export default function MemberDetailModal({
  member,
  agentCalls,
  onClose,
}: MemberDetailModalProps) {
  return (
    <Modal
      open={!!member}
      onClose={onClose}
      size="xl"
      title={member?.name ?? "Team member"}
      description="Member profile, performance and recent calls"
    >
      {member ? (
        <div className="space-y-5">
          <div className="flex flex-col gap-4 rounded-2xl border border-white/[0.07] bg-white/[0.03] p-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex min-w-0 items-center gap-3">
              <span className="grid h-14 w-14 shrink-0 place-items-center rounded-2xl bg-gradient-to-br from-[#7c5cfc]/30 to-[#3b82f6]/20 text-[16px] font-semibold text-[#dcd7ff] ring-1 ring-white/10">
                {initials(member.name)}
              </span>
              <div className="min-w-0">
                <p className="truncate text-[16px] font-semibold text-white">
                  {member.name}
                </p>
                <div className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-[12px] text-slate-400">
                  <span className="inline-flex items-center gap-1.5">
                    <Mail className="h-3.5 w-3.5 text-slate-500" />
                    <span className="truncate">{member.email || "—"}</span>
                  </span>
                  {member.phone ? (
                    <span className="inline-flex items-center gap-1.5">
                      <Phone className="h-3.5 w-3.5 text-slate-500" />
                      {member.phone}
                    </span>
                  ) : null}
                  {member.joinDate ? (
                    <span className="inline-flex items-center gap-1.5">
                      <CalendarDays className="h-3.5 w-3.5 text-slate-500" />
                      Joined {member.joinDate}
                    </span>
                  ) : null}
                </div>
              </div>
            </div>
            <StatusIndicator
              tone={STATUS_TONE[member.status] ?? "neutral"}
              label={STATUS_LABEL[member.status] ?? "Offline"}
              pulse={member.status === "active"}
            />
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] px-3 py-3 text-center">
              <p className="text-[10.5px] uppercase tracking-wide text-slate-500">
                Total calls
              </p>
              <p className="mt-1 text-[20px] font-bold text-white">
                {member.totalCalls}
              </p>
            </div>
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] px-3 py-3 text-center">
              <p className="text-[10.5px] uppercase tracking-wide text-slate-500">
                Avg score
              </p>
              <p className="mt-1 text-[20px] font-bold text-white">
                {member.avgScore}
                <span className="text-[11px] font-normal text-slate-500">
                  /100
                </span>
              </p>
            </div>
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] px-3 py-3 text-center">
              <p className="text-[10.5px] uppercase tracking-wide text-slate-500">
                Avg duration
              </p>
              <p className="mt-1 text-[20px] font-bold text-white">
                {member.avgCallDuration}
              </p>
            </div>
          </div>

          <div>
            <div className="mb-2 flex items-center justify-between">
              <h3 className="text-[13px] font-semibold text-white">
                Recent calls
              </h3>
              <span className="text-[11.5px] text-slate-500">
                {agentCalls.length} total
              </span>
            </div>

            {agentCalls.length === 0 ? (
              <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-white/10 bg-white/[0.02] px-4 py-10 text-center">
                <UserRound className="h-6 w-6 text-slate-600" />
                <p className="mt-2 text-[13px] font-medium text-slate-300">
                  No calls recorded yet
                </p>
                <p className="mt-0.5 text-[12px] text-slate-500">
                  Calls will appear here once this member uploads recordings.
                </p>
              </div>
            ) : (
              <div className="max-h-64 overflow-y-auto rounded-xl border border-white/[0.07]">
                <table className="w-full text-left text-[12.5px]">
                  <thead className="sticky top-0 bg-[#0b1020] text-[10.5px] uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="px-3 py-2 font-medium">Date</th>
                      <th className="px-3 py-2 font-medium">
                        <span className="inline-flex items-center gap-1">
                          <Clock className="h-3 w-3" /> Duration
                        </span>
                      </th>
                      <th className="px-3 py-2 text-right font-medium">Score</th>
                    </tr>
                  </thead>
                  <tbody>
                    {agentCalls.map((call) => (
                      <tr
                        key={call.id}
                        className="border-t border-white/[0.05] text-slate-300 transition-colors hover:bg-white/[0.03]"
                      >
                        <td className="px-3 py-2.5">
                          {formatDate(call.call_date || call.created_at)}
                        </td>
                        <td className="px-3 py-2.5 text-slate-400">
                          {formatDuration(call.duration)}
                        </td>
                        <td className="px-3 py-2.5 text-right">
                          <Badge variant={scoreTone(call.behavioral_score)}>
                            {call.behavioral_score != null
                              ? `${Math.round(call.behavioral_score)}/100`
                              : "N/A"}
                          </Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      ) : null}
    </Modal>
  );
}
