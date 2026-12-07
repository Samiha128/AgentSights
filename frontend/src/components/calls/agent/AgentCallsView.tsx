"use client";

import { useEffect, useState } from "react";
import { Headphones, Sparkles } from "lucide-react";
import {
  Badge,
  CSATBadge,
  PageHeader,
  SearchInput,
  StatsCard,
} from "@/components/ui";
import CallDetailModal from "@/components/call-detail";
import { callsApi } from "@/lib/api";
import { DEMO_CALLS } from "@/lib/demoData";

interface Call {
  id: number;
  agentName: string;
  callDate: string;
  duration: number;
  sentiment: "positive" | "neutral" | "negative";
  status: "analyzed" | "pending" | "failed";
  score?: number;
  predictedCsat?: number | null;
}

const SENTIMENT_VARIANT = {
  positive: "success",
  neutral: "info",
  negative: "danger",
} as const;

function formatDuration(seconds: number): string {
  const minutes = Math.floor(seconds / 60);
  return `${minutes}:${String(seconds % 60).padStart(2, "0")}`;
}

export default function AgentCallsView() {
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCallId, setSelectedCallId] = useState<number | null>(null);
  const [calls, setCalls] = useState<Call[]>([]);
  const [loading, setLoading] = useState(true);
  const [isDemo, setIsDemo] = useState(false);

  useEffect(() => {
    const fetchMyCalls = async () => {
      try {
        setLoading(true);
        const response = await callsApi.getMyCalls();
        const data = response.data || [];
        setCalls(
          data.map((call: any) => ({
            id: call.id,
            agentName: call.agent_name || call.agent?.username || "You",
            callDate: call.call_date
              ? new Date(call.call_date).toLocaleString()
              : "",
            duration: call.duration || 0,
            sentiment: call.sentiment || "neutral",
            status: call.status || "analyzed",
            score: call.score,
            predictedCsat: call.predicted_csat ?? null,
          })),
        );
        setIsDemo(false);
      } catch (error) {
        console.error("Failed to fetch my calls:", error);
        setCalls(
          DEMO_CALLS.slice(0, 5).map((call) => ({
            id: call.id,
            agentName: call.agent_name,
            callDate: new Date(call.call_date).toLocaleString(),
            duration: call.duration,
            sentiment: call.sentiment,
            status: call.status,
            score: call.score,
            predictedCsat: call.predicted_csat,
          })),
        );
        setIsDemo(true);
      } finally {
        setLoading(false);
      }
    };

    fetchMyCalls();
  }, []);

  const filteredCalls = calls.filter((call) =>
    call.agentName.toLowerCase().includes(searchQuery.toLowerCase()),
  );

  if (loading) {
    return (
      <div className="space-y-6" aria-busy="true" aria-label="Loading calls">
        <div className="h-9 w-56 animate-pulse rounded-lg bg-white/[0.05]" />
        <div className="h-[400px] animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="My recordings"
        title="My Calls"
        subtitle="Review your uploaded recordings and their analysis results"
        action={
          isDemo ? (
            <Badge variant="warning">
              <Sparkles className="h-3 w-3" /> Demo data
            </Badge>
          ) : undefined
        }
      />

      <div className="grid grid-cols-1 gap-5 sm:grid-cols-3">
        <StatsCard
          icon={Headphones}
          accent="violet"
          label="My Calls"
          value={calls.length}
        />
        <StatsCard
          icon={Headphones}
          accent="emerald"
          label="Analyzed"
          value={calls.filter((c) => c.status === "analyzed").length}
        />
        <StatsCard
          icon={Headphones}
          accent="cyan"
          label="Avg Score"
          value={
            calls.length > 0
              ? `${Math.round(
                  calls.reduce((sum, c) => sum + (c.score || 0), 0) /
                    calls.length,
                )}%`
              : "0%"
          }
        />
      </div>

      <div className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-4 backdrop-blur-sm">
        <SearchInput
          value={searchQuery}
          onChange={setSearchQuery}
          placeholder="Search my calls..."
          className="w-full md:max-w-md"
          aria-label="Search my calls"
        />
      </div>

      <section className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-5 backdrop-blur-sm sm:p-6">
        <h2 className="mb-5 flex items-center gap-2 text-[15px] font-semibold text-white">
          <Headphones className="h-4 w-4 text-[#a5b4fc]" />
          Recent Recordings ({filteredCalls.length})
        </h2>

        {filteredCalls.length === 0 ? (
          <div className="rounded-xl border border-dashed border-white/10 bg-white/[0.02] px-5 py-10 text-center text-sm text-slate-400">
            No recordings yet. Upload a call to see it here.
          </div>
        ) : (
          <div className="space-y-3">
            {filteredCalls.map((call) => (
              <button
                key={call.id}
                type="button"
                onClick={() => setSelectedCallId(call.id)}
                className="flex w-full items-center justify-between gap-4 rounded-xl border border-white/[0.06] bg-white/[0.02] p-4 text-left transition-all hover:border-white/[0.12] hover:bg-white/[0.04]"
              >
                <div className="min-w-0 flex-1">
                  <div className="mb-1 flex flex-wrap items-center gap-3">
                    <p className="text-sm font-semibold text-white">
                      {call.agentName}
                    </p>
                    <Badge variant={SENTIMENT_VARIANT[call.sentiment]}>
                      {call.sentiment}
                    </Badge>
                    {call.predictedCsat != null && (
                      <CSATBadge score={call.predictedCsat} />
                    )}
                  </div>
                  <p className="text-xs text-slate-500">{call.callDate}</p>
                </div>
                <div className="flex shrink-0 items-center gap-6 text-center">
                  <div>
                    <p className="mb-1 text-xs text-slate-500">Duration</p>
                    <p className="text-sm font-semibold text-white">
                      {formatDuration(call.duration)}
                    </p>
                  </div>
                  {call.score != null && (
                    <div>
                      <p className="mb-1 text-xs text-slate-500">Score</p>
                      <p className="text-sm font-bold text-white">
                        {call.score}%
                      </p>
                    </div>
                  )}
                </div>
              </button>
            ))}
          </div>
        )}
      </section>

      {selectedCallId && (
        <CallDetailModal
          callId={selectedCallId}
          onClose={() => setSelectedCallId(null)}
        />
      )}
    </div>
  );
}
