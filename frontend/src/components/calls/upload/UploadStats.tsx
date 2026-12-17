import React from "react";
import { CheckCircle2, Clock3, FileAudio } from "lucide-react";

const STATS = [
  {
    icon: FileAudio,
    label: "Accepted formats",
    value: "MP3, WAV, M4A, OGG",
    tone: "border-[#8b85ff]/20 bg-[#7c5cfc]/10 text-[#c7d2fe]",
  },
  {
    icon: Clock3,
    label: "Max file size",
    value: "100 MB",
    tone: "border-sky-400/20 bg-sky-400/10 text-sky-300",
  },
  {
    icon: CheckCircle2,
    label: "Analysis time",
    value: "a few minutes (CPU)",
    tone: "border-emerald-400/20 bg-emerald-400/10 text-emerald-300",
  },
];

export default function UploadStats() {
  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
      {STATS.map(({ icon: Icon, label, value, tone }) => (
        <div
          key={label}
          className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-5 backdrop-blur-sm"
        >
          <div
            className={`mb-4 flex h-10 w-10 items-center justify-center rounded-xl border ${tone}`}
          >
            <Icon className="h-5 w-5" />
          </div>
          <p className="text-[12px] text-slate-500">{label}</p>
          <p className="mt-1 text-sm font-semibold text-slate-100">{value}</p>
        </div>
      ))}
    </div>
  );
}
