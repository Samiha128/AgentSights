"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { CheckCircle2 } from "lucide-react";
import { Button, PageHeader, useToast } from "@/components/ui";
import { useAnalysisStore } from "@/store/analysisStore";
import DropZone from "./DropZone";
import FileListItem, { UploadedFile } from "./FileListItem";
import ModelSelector from "./ModelSelector";
import UploadStats from "./UploadStats";
import UploadTips from "./UploadTips";

const formatFileSize = (bytes: number): string => {
  if (bytes === 0) return "0 Bytes";
  const k = 1024;
  const sizes = ["Bytes", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + " " + sizes[i];
};

const validateFile = (file: File): string | null => {
  const allowedTypes = [
    "audio/mpeg",
    "audio/wav",
    "audio/mp3",
    "audio/m4a",
    "audio/ogg",
    "audio/webm",
  ];
  const maxSize = 100 * 1024 * 1024; // 100MB

  if (
    !allowedTypes.includes(file.type) &&
    !file.name.match(/\.(mp3|wav|m4a|ogg|webm)$/i)
  ) {
    return "Invalid file type. Please upload audio files only (MP3, WAV, M4A, OGG, WebM)";
  }

  if (file.size > maxSize) {
    return "File size exceeds 100MB limit";
  }

  return null;
};

export default function UploadCall() {
  const toast = useToast();
  const { setFiles, setSummarizationModel } = useAnalysisStore();
  const [uploadedFiles, setUploadedFiles] = useState<UploadedFile[]>([]);
  const [isDragging, setIsDragging] = useState(false);
  const [selectedModel, setSelectedModel] = useState<"gpt4" | "local">("gpt4");
  const intervalsRef = useRef<ReturnType<typeof setInterval>[]>([]);

  useEffect(() => {
    const intervals = intervalsRef.current;
    return () => {
      intervals.forEach((interval) => clearInterval(interval));
      intervals.length = 0;
    };
  }, []);

  const hasSuccessfulUploads = uploadedFiles.some((f) => f.status === "success");
  const allFilesUploaded =
    uploadedFiles.length > 0 &&
    uploadedFiles.every((f) => f.status === "success" || f.status === "error");

  const handleStartAnalysis = useCallback(() => {
    const successfulFiles = uploadedFiles.filter((f) => f.status === "success");
    if (successfulFiles.length === 0) {
      toast.error("No files ready for analysis.");
      return;
    }
    setSummarizationModel(selectedModel);
    setUploadedFiles([]);
    setFiles(
      successfulFiles.map((f) => ({
        file: f.file,
        name: f.file.name,
        size: f.file.size,
      })),
    );
    toast.success(
      `Analysis started for ${successfulFiles.length} recording${
        successfulFiles.length === 1 ? "" : "s"
      }.`,
    );
  }, [uploadedFiles, selectedModel, setFiles, setSummarizationModel, toast]);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  }, []);

  const processFiles = useCallback(
    (files: FileList | File[]) => {
      const fileArray = Array.from(files);

      fileArray.forEach((file) => {
        const error = validateFile(file);

        const newFile: UploadedFile = {
          file,
          progress: 0,
          status: error ? "error" : "pending",
          error: error || undefined,
        };

        setUploadedFiles((prev) => [...prev, newFile]);

        if (error) {
          toast.error(`${file.name}: ${error}`);
          return;
        }

        setUploadedFiles((prev) =>
          prev.map((f) =>
            f.file === file ? { ...f, status: "uploading" } : f,
          ),
        );

        let progress = 0;
        const interval = setInterval(() => {
          progress = Math.min(progress + 20, 100);
          setUploadedFiles((prev) =>
            prev.map((f) => {
              if (f.file === file && f.status === "uploading") {
                const newStatus = progress === 100 ? "success" : "uploading";
                if (progress === 100) clearInterval(interval);
                return { ...f, progress, status: newStatus };
              }
              return f;
            }),
          );
        }, 200);
        intervalsRef.current.push(interval);
      });
    },
    [toast],
  );

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragging(false);
      processFiles(e.dataTransfer.files);
    },
    [processFiles],
  );

  const handleFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      processFiles(e.target.files);
    }
    e.target.value = "";
  };

  const removeFile = (file: File) => {
    setUploadedFiles((prev) => prev.filter((f) => f.file !== file));
  };

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="New analysis"
        title="Upload call recording"
        subtitle="Upload your call recordings for AI analysis and performance insights."
        action={
          <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.04] px-3 py-1.5 text-[12px] text-slate-400">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
            Local demo · no backend
          </div>
        }
      />

      <UploadStats />

      {uploadedFiles.length === 0 ? (
        <DropZone
          isDragging={isDragging}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          onFileInput={handleFileInput}
        />
      ) : (
        <div className="rounded-2xl border border-dashed border-white/[0.1] bg-white/[0.02] p-4 sm:p-6">
          <div className="mb-4 flex items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-semibold text-white">Recordings</h3>
              <p className="mt-0.5 text-xs text-slate-500">
                {uploadedFiles.length} file
                {uploadedFiles.length === 1 ? "" : "s"} selected
              </p>
            </div>
            <label className="inline-flex h-9 cursor-pointer items-center justify-center gap-2 rounded-lg border border-white/[0.1] bg-white/[0.04] px-3 text-xs font-medium text-slate-300 transition-colors hover:border-white/20 hover:text-white">
              <input
                type="file"
                className="sr-only"
                accept="audio/*,.mp3,.wav,.m4a,.ogg,.webm"
                multiple
                onChange={handleFileInput}
              />
              Add more
            </label>
          </div>

          <div className="space-y-3">
            {uploadedFiles.map((uploadedFile, index) => (
              <FileListItem
                key={`${uploadedFile.file.name}-${uploadedFile.file.size}-${index}`}
                uploadedFile={uploadedFile}
                onRemove={removeFile}
                formatFileSize={formatFileSize}
              />
            ))}
          </div>

          {hasSuccessfulUploads && allFilesUploaded && (
            <>
              <div className="mt-6 border-t border-white/[0.06] pt-5">
                <ModelSelector
                  selectedModel={selectedModel}
                  onSelectModel={setSelectedModel}
                />
              </div>
              <div className="mt-2 border-t border-white/[0.06] pt-5">
                <Button
                  size="lg"
                  fullWidth
                  onClick={handleStartAnalysis}
                >
                  <CheckCircle2 className="h-5 w-5" />
                  Send for analysis
                </Button>
                <p className="mt-3 text-center text-[11px] text-slate-500">
                  Simulated upload and analysis. Nothing is sent to a server.
                </p>
              </div>
            </>
          )}
        </div>
      )}

      <UploadTips />
    </div>
  );
}
