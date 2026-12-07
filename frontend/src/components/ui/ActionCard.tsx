import Link from "next/link";
import type { LucideIcon } from "lucide-react";
import { ArrowRight } from "lucide-react";

export type ActionAccent = "violet" | "blue" | "cyan" | "emerald";

export interface ActionCardProps {
  href: string;
  icon: LucideIcon;
  title: string;
  description: string;
  accent?: ActionAccent;
  className?: string;
}

const ACCENTS: Record<ActionAccent, string> = {
  violet: "from-[#7c5cfc]/25 to-[#635bff]/5 text-[#a5b4fc]",
  blue: "from-[#3b82f6]/25 to-[#3b82f6]/5 text-[#93c5fd]",
  cyan: "from-[#22d3ee]/25 to-[#22d3ee]/5 text-[#67e8f9]",
  emerald: "from-[#10b981]/25 to-[#10b981]/5 text-[#6ee7b7]",
};

export default function ActionCard({
  href,
  icon: Icon,
  title,
  description,
  accent = "violet",
  className = "",
}: ActionCardProps) {
  return (
    <Link
      href={href}
      className={`group flex items-center gap-4 rounded-2xl border border-white/[0.07] bg-white/[0.03] p-5 backdrop-blur-sm transition-all duration-200 hover:-translate-y-0.5 hover:border-white/[0.14] hover:bg-white/[0.05] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#a5b4fc]/70 focus-visible:ring-offset-2 focus-visible:ring-offset-[#070B1A] ${className}`}
    >
      <span
        className={`grid h-12 w-12 shrink-0 place-items-center rounded-xl bg-gradient-to-br ring-1 ring-white/10 ${ACCENTS[accent]}`}
      >
        <Icon className="h-6 w-6" strokeWidth={1.7} />
      </span>
      <div className="min-w-0 flex-1">
        <p className="text-[15px] font-semibold text-white">{title}</p>
        <p className="mt-0.5 text-[13px] leading-relaxed text-slate-400">
          {description}
        </p>
      </div>
      <ArrowRight className="h-4 w-4 shrink-0 text-slate-500 transition-all duration-200 group-hover:translate-x-0.5 group-hover:text-white" />
    </Link>
  );
}
