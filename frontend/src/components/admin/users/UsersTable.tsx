import {
  Users,
  Edit,
  Trash2,
  Building2,
  Calendar,
  UserCheck,
} from "lucide-react";
import { Badge } from "@/components/ui";

interface User {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  role: "admin" | "head_of_department" | "agent";
  company_name?: string | null;
  reporting_to_name?: string | null;
  is_active: boolean;
  created_at: string;
}

interface UsersTableProps {
  users: User[];
  currentUserId?: number;
  onEdit: (user: User) => void;
  onDelete: (id: number) => void;
}

export default function UsersTable({
  users,
  currentUserId,
  onEdit,
  onDelete,
}: UsersTableProps) {
  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  };

  const getRoleBadge = (role: string) => {
    const roleMap: Record<
      string,
      { variant: "accent" | "info" | "neutral"; label: string }
    > = {
      admin: { variant: "accent", label: "Admin" },
      head_of_department: { variant: "info", label: "Head" },
      agent: { variant: "neutral", label: "Agent" },
    };
    return roleMap[role] || { variant: "neutral", label: role };
  };

  const getInitials = (firstName: string, lastName: string) => {
    return `${firstName.charAt(0)}${lastName.charAt(0)}`.toUpperCase();
  };

  return (
    <section className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-5 backdrop-blur-sm sm:p-6">
      <h2 className="mb-5 flex items-center gap-2 text-[15px] font-semibold text-white">
        <Users className="h-4 w-4 text-[#a5b4fc]" />
        All Users ({users.length})
      </h2>

      {users.length === 0 ? (
        <div className="rounded-xl border border-dashed border-white/10 bg-white/[0.02] px-5 py-10 text-center text-sm text-slate-400">
          No users found. Try a different search or role filter.
        </div>
      ) : (
        <div className="space-y-3">
          {users.map((user) => {
            const roleBadge = getRoleBadge(user.role);
            const isSelf = currentUserId === user.id;
            return (
              <div
                key={user.id}
                className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-4 transition-all hover:border-white/[0.12] hover:bg-white/[0.04] sm:p-5"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="flex min-w-0 flex-1 items-start gap-4">
                    <div className="grid h-12 w-12 shrink-0 place-items-center rounded-full border border-[#8b85ff]/20 bg-gradient-to-br from-[#7c5cfc]/25 to-[#22d3ee]/10">
                      <span className="text-sm font-semibold text-[#c4b5fd]">
                        {getInitials(user.first_name, user.last_name)}
                      </span>
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="mb-1 flex flex-wrap items-center gap-3">
                        <h3 className="text-base font-semibold text-white">
                          {user.first_name} {user.last_name}
                        </h3>
                        <Badge variant={roleBadge.variant}>
                          {roleBadge.label}
                        </Badge>
                        {user.is_active && (
                          <Badge variant="success">Active</Badge>
                        )}
                      </div>
                      <p className="mb-1 text-sm text-slate-400">
                        @{user.username}
                      </p>
                      <p className="truncate text-sm text-slate-500">
                        {user.email}
                      </p>
                    </div>
                  </div>

                  <div className="flex shrink-0 items-center gap-2">
                    <button
                      type="button"
                      onClick={() => onEdit(user)}
                      aria-label={`Edit ${user.first_name} ${user.last_name}`}
                      className="grid h-9 w-9 place-items-center rounded-lg border border-white/[0.08] bg-white/[0.04] text-slate-400 transition-colors hover:border-[#8b85ff]/30 hover:bg-[#7c5cfc]/10 hover:text-[#c4b5fd]"
                    >
                      <Edit className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => onDelete(user.id)}
                      disabled={isSelf}
                      aria-label={
                        isSelf
                          ? "You cannot delete your own account"
                          : `Delete ${user.first_name} ${user.last_name}`
                      }
                      title={
                        isSelf
                          ? "You cannot delete your own account"
                          : "Delete user"
                      }
                      className={`grid h-9 w-9 place-items-center rounded-lg border transition-colors ${
                        isSelf
                          ? "cursor-not-allowed border-white/[0.06] bg-white/[0.02] text-slate-600 opacity-50"
                          : "border-white/[0.08] bg-white/[0.04] text-slate-400 hover:border-rose-400/30 hover:bg-rose-500/10 hover:text-rose-300"
                      }`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                <div className="mt-4 grid grid-cols-2 gap-4 border-t border-white/[0.06] pt-4 md:grid-cols-3">
                  <div>
                    <p className="mb-1 text-xs text-slate-500">Company</p>
                    <p className="flex items-center gap-1 text-sm text-slate-200">
                      <Building2 className="h-4 w-4 text-[#a5b4fc]" />
                      <span className="truncate">{user.company_name || "Unassigned"}</span>
                    </p>
                  </div>
                  {user.reporting_to_name && (
                    <div>
                      <p className="mb-1 text-xs text-slate-500">Reports To</p>
                      <p className="flex items-center gap-1 text-sm text-slate-200">
                        <UserCheck className="h-4 w-4 text-slate-500" />
                        <span className="truncate">{user.reporting_to_name}</span>
                      </p>
                    </div>
                  )}
                  <div>
                    <p className="mb-1 text-xs text-slate-500">Joined</p>
                    <p className="flex items-center gap-1 text-sm text-slate-200">
                      <Calendar className="h-4 w-4 text-slate-500" />
                      {formatDate(user.created_at)}
                    </p>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
