"use client";

import { useEffect, useState } from "react";
import { UploadCall } from "@/components/calls";
import AnalysisProgress from "@/components/calls/analysis-progress/AnalysisProgress";
import { isAnalysisInProgress } from "@/lib/activeAnalysis";
import { useAnalysisStore } from "@/store/analysisStore";

type Mode = "upload" | "analysis" | null;

export default function UploadCallPage() {
  const { files } = useAnalysisStore();
  const [mode, setMode] = useState<Mode>(null);

  useEffect(() => {
    if (files.length > 0 || isAnalysisInProgress()) {
      setMode("analysis");
    } else {
      setMode("upload");
    }
    // Only decide the initial view; later changes are handled below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (files.length > 0) {
      setMode("analysis");
    }
  }, [files.length]);

  if (mode === null) {
    return (
      <div className="flex min-h-[50vh] items-center justify-center">
        <div className="flex items-center gap-3 text-sm text-slate-400">
          <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/15 border-t-[#a5b4fc]" />
          Preparing workspace…
        </div>
      </div>
    );
  }

  if (mode === "analysis") {
    return <AnalysisProgress onDone={() => setMode("upload")} />;
  }

  return <UploadCall />;
}
