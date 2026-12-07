import { FileText } from "lucide-react";

export default function EmptyState() {
  return (
    <div className="rounded-2xl border border-dashed border-white/10 bg-white/[0.02] px-6 py-16 text-center">
      <span className="mx-auto grid h-14 w-14 place-items-center rounded-2xl border border-white/10 bg-white/[0.04]">
        <FileText className="h-7 w-7 text-slate-500" />
      </span>
      <h3 className="mt-4 text-base font-semibold text-white">
        No reports found
      </h3>
      <p className="mt-1 text-[13px] text-slate-400">
        Try adjusting your filters or search query
      </p>
    </div>
  );
}
