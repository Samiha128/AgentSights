import React from "react";
import { Check, Lightbulb, Sparkles } from "lucide-react";

const TIPS = [
  {
    icon: Lightbulb,
    title: "Best practices",
    tone: "border-[#8b85ff]/20 bg-[#7c5cfc]/10 text-[#c7d2fe]",
    items: [
      "Ensure clear audio quality for accurate analysis",
      "Upload calls within 24 hours for timely feedback",
      "Include complete conversations (intro to outro)",
      "Avoid background noise when possible",
    ],
  },
  {
    icon: Sparkles,
    title: "What you'll get",
    tone: "border-sky-400/20 bg-sky-400/10 text-sky-300",
    items: [
      "Emotional sentiment analysis",
      "Behavioral pattern insights",
      "Personalized coaching tips",
      "Performance scoring",
    ],
  },
];

export default function UploadTips() {
  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
      {TIPS.map(({ icon: Icon, title, tone, items }) => (
        <div
          key={title}
          className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-6 backdrop-blur-sm"
        >
          <div className="flex items-start gap-3">
            <div
              className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border ${tone}`}
            >
              <Icon className="h-5 w-5" />
            </div>
            <div>
              <h4 className="font-semibold text-white">{title}</h4>
              <ul className="mt-3 space-y-2">
                {items.map((item) => (
                  <li
                    key={item}
                    className="flex items-start gap-2 text-sm leading-relaxed text-slate-400"
                  >
                    <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-300/80" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
