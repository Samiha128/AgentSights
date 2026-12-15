"use client";

import { useState, useEffect } from "react";
import { PageHeader, SearchInput } from "@/components/ui";
import { TeamMemberList, MemberDetailModal } from "@/components/team";
import { usersApi, callsApi } from "@/lib/api";
import { errorMessage } from "@/lib/mappers";
import ErrorPanel from "@/components/ui/ErrorPanel";
import { Users, Phone } from "lucide-react";
import { StatsCard } from "@/components/ui";

interface CallItem {
  id: number;
  agent: number;
  agent_name: string;
  call_date: string;
  duration: number | null;
  behavioral_score: number | null;
  created_at: string;
}

interface TeamMember {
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

function formatDuration(seconds: number | null | undefined): string {
  if (!seconds || seconds <= 0) return "0:00";
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}:${s.toString().padStart(2, "0")}`;
}

export default function MyTeam() {
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedMember, setSelectedMember] = useState<TeamMember | null>(null);
  const [selectedMemberCalls, setSelectedMemberCalls] = useState<CallItem[]>(
    [],
  );
  const [teamMembers, setTeamMembers] = useState<TeamMember[]>([]);
  const [teamCallsMap, setTeamCallsMap] = useState<Record<number, CallItem[]>>(
    {},
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    const fetchTeam = async () => {
      try {
        setLoading(true);
        setError(null);

        const [subordinates, rawCalls]: [any[], any[]] = await Promise.all([
          usersApi.listSubordinates(),
          callsApi.listVisibleCalls(),
        ]);

        const allCalls: CallItem[] = rawCalls.map((c: any) => ({
          id: c.id,
          agent: c.agent_id,
          agent_name: c.agent_name ?? "",
          call_date: c.created_at,
          duration: c.duration_sec ?? null,
          behavioral_score: c.score ?? c.behavioral_score ?? null,
          created_at: c.created_at,
        }));

        const callsByAgent: Record<number, CallItem[]> = {};
        for (const call of allCalls) {
          if (!callsByAgent[call.agent]) callsByAgent[call.agent] = [];
          callsByAgent[call.agent].push(call);
        }
        setTeamCallsMap(callsByAgent);

        const mapped: TeamMember[] = subordinates.map(
          (user: any) => {
            const agentCalls = callsByAgent[user.id] || [];
            const totalCalls = agentCalls.length;

            // Compute avg duration
            const durCalls = agentCalls.filter(
              (c) => c.duration && c.duration > 0,
            );
            const avgDurationSec =
              durCalls.length > 0
                ? durCalls.reduce((sum, c) => sum + (c.duration || 0), 0) /
                  durCalls.length
                : 0;
            const avgCallDuration = formatDuration(Math.round(avgDurationSec));

            // Compute avg score directly from calls' behavioral_score (0-100 scale)
            const scoredCalls = agentCalls.filter(
              (c: any) => c.behavioral_score != null && c.behavioral_score > 0,
            );
            const avgScore =
              scoredCalls.length > 0
                ? Math.round(
                    scoredCalls.reduce(
                      (sum: number, c: any) => sum + c.behavioral_score,
                      0,
                    ) / scoredCalls.length,
                  )
                : 0;

            const reports: any[] = [];
            const latestReport: any = undefined;

            // ── Trend: compute from calls' behavioral_score if available ──
            let trend: "up" | "down" | "stable" = "stable";
            if (scoredCalls.length >= 2) {
              // Sort oldest→newest
              const sorted = [...scoredCalls].sort(
                (a, b) =>
                  new Date(a.call_date || a.created_at).getTime() -
                  new Date(b.call_date || b.created_at).getTime(),
              );
              const half = Math.ceil(sorted.length / 2);
              const older = sorted.slice(0, half);
              const newer = sorted.slice(half);
              const avgOlder =
                older.reduce((s, c) => s + (c.behavioral_score ?? 0), 0) /
                older.length;
              const avgNewer =
                newer.reduce((s, c) => s + (c.behavioral_score ?? 0), 0) /
                newer.length;
              const diff = avgNewer - avgOlder;
              if (diff >= 3) trend = "up";
              else if (diff <= -3) trend = "down";
              else trend = "stable";
            } else if (latestReport?.behavioral_trend) {
              const rawTrend = latestReport.behavioral_trend;
              trend =
                rawTrend === "improving"
                  ? "up"
                  : rawTrend === "declining"
                    ? "down"
                    : "stable";
            }

            // ── Performance history: group calls by month ──
            let performanceData: { month: string; score: number }[] = [];
            if (scoredCalls.length > 0) {
              const byMonth: Record<
                string,
                { label: string; sum: number; count: number }
              > = {};
              for (const c of scoredCalls) {
                const d = new Date(c.call_date || c.created_at);
                const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
                const label = d.toLocaleDateString("en-US", {
                  month: "short",
                  year: "2-digit",
                });
                if (!byMonth[key]) byMonth[key] = { label, sum: 0, count: 0 };
                byMonth[key].sum += c.behavioral_score ?? 0;
                byMonth[key].count++;
              }
              performanceData = Object.keys(byMonth)
                .sort()
                .slice(-6)
                .map((k) => ({
                  month: byMonth[k].label,
                  score: Math.round(byMonth[k].sum / byMonth[k].count),
                }));
            } else {
              // Fallback: use reports (score is 0-1, convert to 0-100)
              performanceData = reports
                .filter((r: any) => r.average_behavioral_score != null)
                .slice(0, 6)
                .reverse()
                .map((r: any) => ({
                  month: new Date(r.start_date).toLocaleDateString("en-US", {
                    month: "short",
                    year: "2-digit",
                  }),
                  score: Math.round((r.average_behavioral_score ?? 0) * 100),
                }));
            }

            return {
              id: user.id,
              name:
                `${user.first_name || ""} ${user.last_name || ""}`.trim() ||
                user.username,
              email: user.email || "",
              phone: user.phone || "",
              joinDate: user.created_at
                ? new Date(user.created_at).toLocaleDateString("en-US", {
                    year: "numeric",
                    month: "short",
                    day: "numeric",
                  })
                : "",
              totalCalls,
              avgScore,
              avgCallDuration,
              trend,
              status: "active" as const,
              performanceData,
            };
          },
        );

        setTeamMembers(mapped);
      } catch (error) {
        setError(errorMessage(error));
      } finally {
        setLoading(false);
      }
    };

    fetchTeam();
  }, [reloadKey]);

  const handleMemberClick = (member: TeamMember) => {
    setSelectedMember(member);
    setSelectedMemberCalls(teamCallsMap[member.id] || []);
  };

  const filteredMembers = teamMembers.filter((member) => {
    const matchesSearch =
      member.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      member.email.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesSearch;
  });

  if (loading) {
    return (
      <div className="space-y-6" aria-busy="true" aria-label="Loading team">
        <div className="h-9 w-56 animate-pulse rounded-lg bg-white/[0.05]" />
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
          <div className="h-[150px] animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]" />
          <div className="h-[150px] animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]" />
        </div>
      </div>
    );
  }

  if (error) {
    return <ErrorPanel message={error} onRetry={() => setReloadKey((k) => k + 1)} />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="People"
        title="My Team"
        subtitle="Manage and monitor your team's performance"
      />

      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
        <StatsCard
          icon={Users}
          accent="violet"
          label="Total Members"
          value={teamMembers.length}
        />
        <StatsCard
          icon={Phone}
          accent="cyan"
          label="Total Calls"
          value={teamMembers.reduce((sum, m) => sum + m.totalCalls, 0)}
        />
      </div>

      <div className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-4 backdrop-blur-sm">
        <SearchInput
          value={searchQuery}
          onChange={setSearchQuery}
          placeholder="Search team members..."
          className="w-full md:max-w-md"
          aria-label="Search team members"
        />
      </div>

      <TeamMemberList
        members={filteredMembers}
        onMemberClick={handleMemberClick}
      />

      <MemberDetailModal
        member={selectedMember}
        agentCalls={selectedMemberCalls}
        onClose={() => {
          setSelectedMember(null);
          setSelectedMemberCalls([]);
        }}
      />
    </div>
  );
}