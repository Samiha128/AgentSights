"use client";

import { Target, TrendingUp } from "lucide-react";
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

interface PerformanceChartsProps {
  performanceData: { month: string; score: number; calls: number }[];
  categoryScores: { category: string; score: number }[];
}

const TOOLTIP_STYLE = {
  backgroundColor: "#0a0d16",
  border: "1px solid rgba(255,255,255,0.12)",
  borderRadius: "10px",
  color: "#e2e8f0",
  fontSize: "12px",
} as const;

export default function PerformanceCharts({
  performanceData,
  categoryScores,
}: PerformanceChartsProps) {
  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <div className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-6 backdrop-blur-sm">
        <h3 className="mb-4 flex items-center gap-2 text-sm font-semibold text-white">
          <TrendingUp className="h-4 w-4 text-[#a5b4fc]" />
          Performance Trend
        </h3>
        <ResponsiveContainer width="100%" height={250}>
          <AreaChart data={performanceData}>
            <defs>
              <linearGradient id="colorScore" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#7c5cfc" stopOpacity={0.35} />
                <stop offset="95%" stopColor="#7c5cfc" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
            <XAxis dataKey="month" stroke="#64748b" tick={{ fontSize: 11 }} />
            <YAxis stroke="#64748b" domain={[0, 100]} tick={{ fontSize: 11 }} />
            <Tooltip contentStyle={TOOLTIP_STYLE} />
            <Area
              type="monotone"
              dataKey="score"
              stroke="#8b85ff"
              fillOpacity={1}
              fill="url(#colorScore)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-6 backdrop-blur-sm">
        <h3 className="mb-4 flex items-center gap-2 text-sm font-semibold text-white">
          <Target className="h-4 w-4 text-[#a5b4fc]" />
          Skill Categories
        </h3>
        <ResponsiveContainer width="100%" height={250}>
          <BarChart data={categoryScores} layout="vertical">
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
            <XAxis
              type="number"
              domain={[0, 100]}
              stroke="#64748b"
              tick={{ fontSize: 11 }}
            />
            <YAxis
              dataKey="category"
              type="category"
              stroke="#64748b"
              width={120}
              tick={{ fontSize: 11 }}
            />
            <Tooltip contentStyle={TOOLTIP_STYLE} />
            <Bar dataKey="score" fill="#7c5cfc" radius={[0, 8, 8, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
