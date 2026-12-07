import { Building2, Edit, Trash2, Calendar, Users } from "lucide-react";
import { Badge } from "@/components/ui";

interface Company {
  id: number;
  name: string;
  industry: string;
  address: string;
  phone: string;
  purpose: string;
  employees: number;
  created_at: string;
  status: "active" | "inactive";
}

interface CompaniesTableProps {
  companies: Company[];
  onEdit: (company: Company) => void;
  onDelete: (id: number) => void;
}

export default function CompaniesTable({
  companies,
  onEdit,
  onDelete,
}: CompaniesTableProps) {
  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  };

  return (
    <section className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-5 backdrop-blur-sm sm:p-6">
      <h2 className="mb-5 flex items-center gap-2 text-[15px] font-semibold text-white">
        <Building2 className="h-4 w-4 text-[#a5b4fc]" />
        All Companies ({companies.length})
      </h2>

      {companies.length === 0 ? (
        <div className="rounded-xl border border-dashed border-white/10 bg-white/[0.02] px-5 py-10 text-center text-sm text-slate-400">
          No companies found. Try a different search or add a new company.
        </div>
      ) : (
        <div className="space-y-3">
          {companies.map((company) => (
            <div
              key={company.id}
              className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-4 transition-all hover:border-white/[0.12] hover:bg-white/[0.04] sm:p-5"
            >
              <div className="flex items-start justify-between gap-4">
                <div className="flex min-w-0 flex-1 items-start gap-4">
                  <div className="grid h-12 w-12 shrink-0 place-items-center rounded-xl border border-[#8b85ff]/20 bg-[#7c5cfc]/10">
                    <Building2 className="h-6 w-6 text-[#a5b4fc]" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="mb-1 flex flex-wrap items-center gap-3">
                      <h3 className="text-base font-semibold text-white">
                        {company.name}
                      </h3>
                      <Badge
                        variant={
                          company.status === "active" ? "success" : "neutral"
                        }
                      >
                        {company.status}
                      </Badge>
                    </div>
                    <p className="mb-1 text-sm text-slate-400">
                      {company.industry}
                    </p>
                    <p className="text-sm text-slate-500">{company.purpose}</p>
                  </div>
                </div>

                <div className="flex shrink-0 items-center gap-2">
                  <button
                    type="button"
                    onClick={() => onEdit(company)}
                    aria-label={`Edit ${company.name}`}
                    className="grid h-9 w-9 place-items-center rounded-lg border border-white/[0.08] bg-white/[0.04] text-slate-400 transition-colors hover:border-[#8b85ff]/30 hover:bg-[#7c5cfc]/10 hover:text-[#c4b5fd]"
                  >
                    <Edit className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => onDelete(company.id)}
                    aria-label={`Delete ${company.name}`}
                    className="grid h-9 w-9 place-items-center rounded-lg border border-white/[0.08] bg-white/[0.04] text-slate-400 transition-colors hover:border-rose-400/30 hover:bg-rose-500/10 hover:text-rose-300"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>

              <div className="mt-4 grid grid-cols-2 gap-4 border-t border-white/[0.06] pt-4 md:grid-cols-4">
                <div>
                  <p className="mb-1 text-xs text-slate-500">Employees</p>
                  <p className="flex items-center gap-1 text-sm font-medium text-slate-200">
                    <Users className="h-4 w-4 text-[#a5b4fc]" />
                    {company.employees}
                  </p>
                </div>
                <div>
                  <p className="mb-1 text-xs text-slate-500">Phone</p>
                  <p className="text-sm text-slate-200">{company.phone}</p>
                </div>
                <div>
                  <p className="mb-1 text-xs text-slate-500">Address</p>
                  <p className="truncate text-sm text-slate-200">
                    {company.address}
                  </p>
                </div>
                <div>
                  <p className="mb-1 text-xs text-slate-500">Created</p>
                  <p className="flex items-center gap-1 text-sm text-slate-200">
                    <Calendar className="h-4 w-4 text-slate-500" />
                    {formatDate(company.created_at)}
                  </p>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
