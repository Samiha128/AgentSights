import React from "react";
import { Check, Cpu, Sparkles } from "lucide-react";

interface ModelSelectorProps {
  selectedModel: "gpt4" | "local";
  onSelectModel: (model: "gpt4" | "local") => void;
}

const MODELS = [
  {
    id: "gpt4" as const,
    name: "OpenAI GPT-4",
    description: "Best summary quality · requires an API key",
    icon: Sparkles,
  },
  {
    id: "local" as const,
    name: "Local AI",
    description: "Runs locally · no API key needed",
    icon: Cpu,
  },
];

export default function ModelSelector({
  selectedModel,
  onSelectModel,
}: ModelSelectorProps) {
  return (
    <div className="mb-4">
      <div className="mb-3 flex items-center justify-between">
        <p className="text-sm font-medium text-slate-200">Summarization model</p>
        <span className="text-[11px] text-slate-500">
          Used for the mock analysis
        </span>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        {MODELS.map((model) => {
          const selected = selectedModel === model.id;
          const Icon = model.icon;
          return (
            <button
              key={model.id}
              type="button"
              onClick={() => onSelectModel(model.id)}
              aria-pressed={selected}
              className={`group relative flex items-start gap-3 rounded-xl border p-4 text-left transition-all ${
                selected
                  ? "border-[#8b85ff]/50 bg-[#7c5cfc]/[0.12] ring-1 ring-[#8b85ff]/30"
                  : "border-white/[0.08] bg-white/[0.02] hover:border-white/20 hover:bg-white/[0.04]"
              }`}
            >
              <div
                className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border ${
                  selected
                    ? "border-[#8b85ff]/30 bg-[#7c5cfc]/20"
                    : "border-white/10 bg-white/[0.04]"
                }`}
              >
                <Icon
                  className={`h-4 w-4 ${
                    selected ? "text-[#c7d2fe]" : "text-slate-400"
                  }`}
                />
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <span
                    className={`text-sm font-medium ${
                      selected ? "text-white" : "text-slate-200"
                    }`}
                  >
                    {model.name}
                  </span>
                  {selected && <Check className="h-3.5 w-3.5 text-[#a5b4fc]" />}
                </div>
                <p className="mt-1 text-xs leading-relaxed text-slate-500">
                  {model.description}
                </p>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
