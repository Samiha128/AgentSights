"use client";

import { useEffect, useState } from "react";
import { Download, FlaskConical, Headphones, Loader2, Play, X } from "lucide-react";
import { useToast } from "@/components/ui";
import { useAnalysisStore } from "@/store/analysisStore";
import { formatDuration } from "@/lib/mappers";

interface Sample {
  id: string;
  file: string;
  title: string;
  description: string;
  expected: string;
  durationSec: number;
}

// Ready-made demo recordings (public/samples). A visitor can download one or analyse it with a single click,
// without owning any call recording. The files are synthetic voices, not real customers.
export default function SampleCalls() {
  const toast = useToast();
  const { setFiles } = useAnalysisStore();
  const [samples, setSamples] = useState<Sample[]>([]);
  const [busy, setBusy] = useState<string | null>(null);
  const [listening, setListening] = useState<string | null>(null); // the card whose audio player is open

  useEffect(() => {
    fetch("/samples/index.json")
      .then((r) => (r.ok ? r.json() : []))
      .then(setSamples)
      .catch(() => setSamples([]));
  }, []);

  if (samples.length === 0) return null;

  const analyse = async (s: Sample) => {
    setBusy(s.id);
    try {
      const res = await fetch(`/samples/${s.file}`);
      if (!res.ok) throw new Error("download failed");
      const file = new File([await res.blob()], s.file, { type: "audio/mpeg" });
      setFiles([{ file, name: file.name, size: file.size }]); // the upload page switches to the live analysis
    } catch {
      toast.error("Could not load the sample. Try the download button and upload it by hand.");
      setBusy(null);
    }
  };

  return (
    <section className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-6 backdrop-blur-sm">
      <div className="flex items-start gap-3">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-[#8b85ff]/20 bg-[#7c5cfc]/10">
          <FlaskConical className="h-4 w-4 text-[#c7d2fe]" />
        </div>
        <div>
          <h3 className="text-sm font-semibold text-white">No recording at hand? Try a sample call</h3>
          <p className="mt-1 text-xs text-slate-500">
            Synthetic demo calls with different outcomes. Analyse one in a click, or download it to see how a file upload works.
          </p>
        </div>
      </div>
      <div className="mt-5 grid gap-3 md:grid-cols-2">
        {samples.map((s) => (
          <div key={s.id} className="flex flex-col justify-between rounded-xl border border-white/[0.06] bg-white/[0.02] p-4">
            <div>
              <div className="flex items-start justify-between gap-3">
                <p className="text-sm font-medium text-slate-200">{s.title}</p>
                <span className="shrink-0 text-[11px] text-slate-500">{formatDuration(s.durationSec)}</span>
              </div>
              <p className="mt-1 text-xs text-slate-400">{s.description}</p>
              <p className="mt-2 text-[11px] text-slate-500">
                <span className="text-slate-400">What we expect: </span>
                {s.expected}
              </p>
            </div>
            <div className="mt-4 flex items-center gap-2">
              <button
                type="button"
                onClick={() => analyse(s)}
                disabled={busy !== null}
                className="inline-flex h-8 items-center gap-1.5 rounded-lg bg-[#635bff] px-3 text-xs font-medium text-white transition-colors hover:bg-[#7c5cfc] disabled:opacity-50"
              >
                {busy === s.id ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
                Analyse this call
              </button>
              <button
                type="button"
                onClick={() => setListening(listening === s.id ? null : s.id)}
                aria-pressed={listening === s.id}
                className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-white/10 px-3 text-xs text-slate-300 transition-colors hover:border-white/20 hover:text-white"
              >
                {listening === s.id ? <X className="h-3.5 w-3.5" /> : <Headphones className="h-3.5 w-3.5" />}
                {listening === s.id ? "Close" : "Listen"}
              </button>
              <a
                href={`/samples/${s.file}`}
                download={s.file}
                className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-white/10 px-3 text-xs text-slate-300 transition-colors hover:border-white/20 hover:text-white"
              >
                <Download className="h-3.5 w-3.5" />
                Download
              </a>
            </div>
            {listening === s.id && (
              <audio controls autoPlay preload="auto" src={`/samples/${s.file}`} className="mt-3 w-full" aria-label={`Sample call: ${s.title}`} />
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
