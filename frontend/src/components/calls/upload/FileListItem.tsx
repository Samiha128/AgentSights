import React from "react";
import {
  AlertCircle,
  CheckCircle2,
  FileAudio,
  Loader2,
  X,
} from "lucide-react";

export interface UploadedFile {
  file: File;
  progress: number;
  status: "pending" | "uploading" | "success" | "error";
  error?: string;
}

interface FileListItemProps {
  uploadedFile: UploadedFile;
  onRemove: (file: File) => void;
  formatFileSize: (bytes: number) => string;
}

const STATUS_META: Record<
  UploadedFile["status"],
  { label: string; className: string }
> = {
  pending: {
    label: "Queued",
    className: "border-white/10 bg-white/[0.04] text-slate-400",
  },
  uploading: {
    label: "Uploading",
    className: "border-sky-400/20 bg-sky-400/10 text-sky-300",
  },
  success: {
    label: "Ready",
    className: "border-emerald-400/20 bg-emerald-400/10 text-emerald-300",
  },
  error: {
    label: "Failed",
    className: "border-rose-400/20 bg-rose-400/10 text-rose-300",
  },
};

export default function FileListItem({
  uploadedFile,
  onRemove,
  formatFileSize,
}: FileListItemProps) {
  const meta = STATUS_META[uploadedFile.status];

  const tileClassName =
    uploadedFile.status === "success"
      ? "border-emerald-400/25 bg-emerald-400/10"
      : uploadedFile.status === "error"
        ? "border-rose-400/25 bg-rose-400/10"
        : uploadedFile.status === "uploading"
          ? "border-sky-400/25 bg-sky-400/10"
          : "border-white/10 bg-white/[0.04]";

  return (
    <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-4 transition-colors hover:border-white/[0.12]">
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 flex-1 items-center gap-3">
          <div
            className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border ${tileClassName}`}
          >
            {uploadedFile.status === "success" ? (
              <CheckCircle2 className="h-5 w-5 text-emerald-300" />
            ) : uploadedFile.status === "error" ? (
              <AlertCircle className="h-5 w-5 text-rose-300" />
            ) : uploadedFile.status === "uploading" ? (
              <Loader2 className="h-5 w-5 animate-spin text-sky-300" />
            ) : (
              <FileAudio className="h-5 w-5 text-slate-400" />
            )}
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2">
              <p className="truncate text-sm font-medium text-slate-200">
                {uploadedFile.file.name}
              </p>
              <span
                className={`shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-medium ${meta.className}`}
              >
                {meta.label}
              </span>
            </div>
            <div className="mt-1 flex items-center gap-3 text-xs text-slate-500">
              <span>{formatFileSize(uploadedFile.file.size)}</span>
              {uploadedFile.status === "uploading" && (
                <span className="text-sky-300">
                  {uploadedFile.progress}%
                </span>
              )}
              {uploadedFile.status === "success" && (
                <span className="text-emerald-300">Ready for analysis</span>
              )}
              {uploadedFile.status === "error" && (
                <span className="truncate text-rose-300">
                  {uploadedFile.error}
                </span>
              )}
            </div>
          </div>
        </div>
        <button
          type="button"
          onClick={() => onRemove(uploadedFile.file)}
          aria-label={`Remove ${uploadedFile.file.name}`}
          className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-white/[0.08] bg-white/[0.03] text-slate-500 transition-colors hover:border-rose-400/30 hover:bg-rose-500/10 hover:text-rose-300"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {uploadedFile.status === "uploading" && (
        <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-white/[0.06]">
          <div
            className="h-full rounded-full bg-gradient-to-r from-[#7c5cfc] to-[#22d3ee] transition-all duration-300"
            style={{ width: `${uploadedFile.progress}%` }}
          />
        </div>
      )}
    </div>
  );
}
