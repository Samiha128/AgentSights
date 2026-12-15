"use client";

import { usePathname, useRouter } from "next/navigation";
import { LogOut, Menu } from "lucide-react";
import { authApi } from "@/lib/api";
import { useAuthStore } from "@/store/authStore";

export interface DashboardNavbarProps {
  onMenuClick?: () => void;
}

const ROLE_LABEL: Record<string, string> = {
  admin: "Administrator",
  head_of_department: "Head of Department",
  agent: "Agent",
};

function titleForPath(pathname: string): string {
  const segment = pathname.split("/").filter(Boolean).pop() ?? "dashboard";
  if (segment === "dashboard") return "Dashboard";
  return segment
    .split("-")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

export default function DashboardNavbar({ onMenuClick }: DashboardNavbarProps) {
  const router = useRouter();
  const pathname = usePathname() || "/dashboard";
  const user = useAuthStore((state) => state.user);
  const clearAuth = useAuthStore((state) => state.clearAuth);

  const displayName =
    `${user?.first_name ?? ""} ${user?.last_name ?? ""}`.trim() ||
    user?.username ||
    "User";
  const initials =
    displayName
      .split(" ")
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part.charAt(0).toUpperCase())
      .join("") || "U";
  const role = user?.role ?? "agent";

  const handleLogout = async () => {
    try {
      await authApi.logout(); // the server clears the httpOnly cookies: JavaScript cannot
    } catch {
      // even if the request fails we leave: the cookies expire by themselves
    }
    clearAuth();
    router.push("/login");
  };

  return (
    <header className="flex h-16 shrink-0 items-center justify-between gap-4 border-b border-white/[0.06] bg-[#070B1A]/70 px-4 backdrop-blur-xl sm:px-6">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={onMenuClick}
          aria-label="Open navigation"
          className="grid h-9 w-9 shrink-0 place-items-center rounded-lg border border-white/10 bg-white/[0.04] text-slate-300 transition-colors hover:bg-white/[0.08] hover:text-white focus:outline-none focus-visible:ring-2 focus-visible:ring-[#a5b4fc]/70 lg:hidden"
        >
          <Menu className="h-4 w-4" />
        </button>
        <div className="min-w-0">
          <p className="truncate text-[13.5px] font-semibold text-white">
            {titleForPath(pathname)}
          </p>
          <p className="hidden text-[11.5px] text-slate-500 sm:block">
            {user?.company_name || "AgentSights workspace"}
          </p>
        </div>
      </div>

      <div className="flex items-center gap-2 sm:gap-3">
        <div className="hidden items-center gap-3 rounded-xl border border-white/[0.07] bg-white/[0.03] py-1.5 pl-1.5 pr-3 sm:flex">
          <span className="grid h-8 w-8 place-items-center rounded-lg bg-gradient-to-br from-[#7c5cfc] to-[#3b82f6] text-[12px] font-semibold text-white">
            {initials}
          </span>
          <div className="min-w-0 leading-tight">
            <p className="max-w-[140px] truncate text-[12.5px] font-semibold text-white">
              {displayName}
            </p>
            <p className="text-[10.5px] font-medium text-slate-500">
              {ROLE_LABEL[role] ?? "Agent"}
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={handleLogout}
          aria-label="Sign out"
          className="inline-flex h-9 items-center gap-2 rounded-lg border border-white/10 bg-white/[0.04] px-2.5 text-[12.5px] font-medium text-slate-300 transition-colors hover:border-rose-400/30 hover:bg-rose-500/[0.1] hover:text-rose-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#a5b4fc]/70 sm:px-3"
        >
          <LogOut className="h-4 w-4" />
          <span className="hidden sm:inline">Sign out</span>
        </button>
      </div>
    </header>
  );
}
