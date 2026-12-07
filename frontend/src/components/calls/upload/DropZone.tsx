import React from "react";
import { UploadCloud } from "lucide-react";

interface DropZoneProps {
  isDragging: boolean;
  onDragOver: (e: React.DragEvent) => void;
  onDragLeave: (e: React.DragEvent) => void;
  onDrop: (e: React.DragEvent) => void;
  onFileInput: (e: React.ChangeEvent<HTMLInputElement>) => void;
}

export default function DropZone({
  isDragging,
  onDragOver,
  onDragLeave,
  onDrop,
  onFileInput,
}: DropZoneProps) {
  return (
    <div
      className={`group relative overflow-hidden rounded-2xl border-2 border-dashed p-8 text-center transition-all duration-200 sm:p-12 ${
        isDragging
          ? "border-[#a5b4fc]/70 bg-[#7c5cfc]/[0.12]"
          : "border-white/[0.1] bg-white/[0.02] hover:border-[#8b85ff]/40 hover:bg-white/[0.035]"
      }`}
      onDragOver={onDragOver}
      onDragLeave={onDragLeave}
      onDrop={onDrop}
    >
      <div className="pointer-events-none absolute -right-16 -top-16 h-40 w-40 rounded-full bg-[#7c5cfc]/10 blur-3xl" />
      <div className="relative flex flex-col items-center justify-center">
        <div
          className={`mb-6 flex h-20 w-20 items-center justify-center rounded-2xl border transition-all ${
            isDragging
              ? "border-[#a5b4fc]/40 bg-[#7c5cfc]/20"
              : "border-white/10 bg-gradient-to-br from-[#7c5cfc]/20 to-[#22d3ee]/10"
          }`}
        >
          <UploadCloud
            className={`h-9 w-9 ${isDragging ? "text-[#c7d2fe]" : "text-[#a5b4fc]"}`}
          />
        </div>
        <h3 className="text-xl font-semibold text-white sm:text-2xl">
          {isDragging ? "Drop your recordings here" : "Drop your audio files here"}
        </h3>
        <p className="mt-2 mb-6 max-w-md text-sm leading-relaxed text-slate-400">
          or click to browse from your computer. Supports MP3, WAV, M4A, OGG, and
          WebM formats
        </p>
        <label className="inline-flex h-11 cursor-pointer items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#7c5cfc] to-[#635bff] px-6 text-sm font-medium text-white shadow-[0_10px_26px_-12px_rgba(124,92,252,0.95)] transition-all hover:brightness-110 focus-within:ring-2 focus-within:ring-[#a5b4fc]/70 focus-within:ring-offset-2 focus-within:ring-offset-[#070B1A]">
          <input
            type="file"
            className="sr-only"
            accept="audio/*,.mp3,.wav,.m4a,.ogg,.webm"
            multiple
            onChange={onFileInput}
          />
          Select files
        </label>
        <p className="mt-4 text-[11px] text-slate-500">
          Up to 100 MB per file · Demo only, files stay in your browser
        </p>
      </div>
    </div>
  );
}
