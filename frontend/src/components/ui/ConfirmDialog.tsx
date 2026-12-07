"use client";

import { AlertTriangle } from "lucide-react";
import Modal from "./Modal";
import Button from "./Button";

export interface ConfirmDialogProps {
  open: boolean;
  onClose: () => void;
  onConfirm: () => void;
  title: string;
  message?: string;
  confirmLabel?: string;
  cancelLabel?: string;
  variant?: "danger" | "primary";
  loading?: boolean;
}

export default function ConfirmDialog({
  open,
  onClose,
  onConfirm,
  title,
  message,
  confirmLabel = "Confirm",
  cancelLabel = "Cancel",
  variant = "danger",
  loading = false,
}: ConfirmDialogProps) {
  return (
    <Modal
      open={open}
      onClose={onClose}
      size="sm"
      footer={
        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={onClose} disabled={loading}>
            {cancelLabel}
          </Button>
          <Button
            variant={variant === "danger" ? "danger" : "primary"}
            onClick={onConfirm}
            loading={loading}
          >
            {confirmLabel}
          </Button>
        </div>
      }
    >
      <div className="flex items-start gap-4">
        <span
          className={`grid h-10 w-10 shrink-0 place-items-center rounded-full ${
            variant === "danger"
              ? "bg-rose-500/[0.12] text-rose-300"
              : "bg-[#7c5cfc]/15 text-[#c4b5fd]"
          }`}
        >
          <AlertTriangle className="h-5 w-5" />
        </span>
        <div>
          <h3 className="text-[15px] font-semibold text-white">{title}</h3>
          {message ? (
            <p className="mt-1.5 text-[13.5px] leading-relaxed text-slate-400">
              {message}
            </p>
          ) : null}
        </div>
      </div>
    </Modal>
  );
}
