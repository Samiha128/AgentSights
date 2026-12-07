import type { ReactNode } from "react";

export interface PageHeaderProps {
  title: string;
  subtitle?: string;
  eyebrow?: string;
  action?: ReactNode;
  className?: string;
}

export default function PageHeader({
  title,
  subtitle,
  eyebrow,
  action,
  className = "",
}: PageHeaderProps) {
  return (
    <div
      className={`flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between ${className}`}
    >
      <div className="min-w-0">
        {eyebrow ? (
          <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-[0.18em] text-[#a5b4fc]">
            {eyebrow}
          </p>
        ) : null}
        <h1 className="truncate text-[24px] font-bold tracking-[-0.02em] text-white sm:text-[28px]">
          {title}
        </h1>
        {subtitle ? (
          <p className="mt-1 text-[14px] leading-relaxed text-slate-400">
            {subtitle}
          </p>
        ) : null}
      </div>
      {action ? <div className="shrink-0">{action}</div> : null}
    </div>
  );
}
