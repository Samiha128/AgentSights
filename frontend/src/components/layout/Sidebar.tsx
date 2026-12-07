"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { LucideIcon } from "lucide-react";
import {
  LayoutDashboard,
  Upload,
  FileText,
  Users,
  Phone,
  Building2,
  Sparkles,
  X,
} from "lucide-react";

export interface SidebarProps {
  userRole: string;
  mobileOpen?: boolean;
  onClose?: () => void;
}

interface NavItem {
  href: string;
  label: string;
  icon: LucideIcon;
}

const NAV_BY_ROLE: Record<string, NavItem[]> = {
  admin: [
    { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
    { href: "/dashboard/companies", label: "Companies", icon: Building2 },
    { href: "/dashboard/users", label: "Users", icon: Users },
  ],
  head_of_department: [
    { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
    { href: "/dashboard/team", label: "My Team", icon: Users },
    { href: "/dashboard/calls", label: "Team Calls", icon: Phone },
  ],
  agent: [
    { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
    { href: "/dashboard/upload-call", label: "Upload Call", icon: Upload },
    { href: "/dashboard/my-reports", label: "My Reports", icon: FileText },
  ],
};

const ROLE_LABEL: Record<string, string> = {
  admin: "Administrator",
  head_of_department: "Head of Department",
  agent: "Agent",
};

function isActive(pathname: string, href: string): boolean {
  if (href === "/dashboard") return pathname === href;
  return pathname === href || pathname.startsWith(`${href}/`);
}

function SidebarContent({
  userRole,
  onNavigate,
}: {
  userRole: string;
  onNavigate?: () => void;
}) {
  const pathname = usePathname() || "/dashboard";
  const items = NAV_BY_ROLE[userRole] ?? NAV_BY_ROLE.agent;

  return (
    <div className="flex h-full flex-col">
      {/* Brand */}
      <div className="flex items-center gap-3 px-5 pb-6 pt-6">
        <span className="grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-[#7c5cfc] to-[#3b82f6] shadow-[0_10px_30px_-10px_rgba(124,92,252,0.9)]">
          <Sparkles className="h-5 w-5 text-white" strokeWidth={2} />
        </span>
        <div className="min-w-0">
          <p className="truncate text-[15px] font-semibold tracking-[-0.01em] text-white">
            AgentSights
          </p>
          <p className="truncate text-[11px] font-medium text-slate-500">
            AI Call Analytics
          </p>
        </div>
      </div>

      <div className="px-3">
        <p className="mb-2 px-3 text-[10.5px] font-semibold uppercase tracking-[0.16em] text-slate-500">
          Workspace
        </p>
        <nav className="flex flex-col gap-1" aria-label="Dashboard navigation">
          {items.map((item) => {
            const active = isActive(pathname, item.href);
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={onNavigate}
                aria-current={active ? "page" : undefined}
                className={`group relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-[13.5px] font-medium transition-all duration-200 ${
                  active
                    ? "bg-gradient-to-r from-[#7c5cfc]/20 to-[#3b82f6]/[0.08] text-white"
                    : "text-slate-400 hover:bg-white/[0.05] hover:text-white"
                }`}
              >
                {active ? (
                  <span className="absolute left-0 top-1/2 h-5 w-[3px] -translate-y-1/2 rounded-full bg-gradient-to-b from-[#a5b4fc] to-[#3b82f6]" />
                ) : null}
                <Icon
                  className={`h-[18px] w-[18px] shrink-0 transition-colors ${
                    active
                      ? "text-[#c4b5fd]"
                      : "text-slate-500 group-hover:text-slate-300"
                  }`}
                  strokeWidth={1.8}
                />
                <span className="truncate">{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </div>

      <div className="mt-auto px-3 pb-5 pt-6">
        <div className="rounded-xl border border-white/[0.07] bg-gradient-to-br from-white/[0.05] to-transparent p-3.5">
          <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#a5b4fc]">
            {ROLE_LABEL[userRole] ?? "Agent"}
          </p>
          <p className="mt-1 text-[12px] leading-relaxed text-slate-500">
            Signed in with role-based access.
          </p>
        </div>
      </div>
    </div>
  );
}

export default function Sidebar({
  userRole,
  mobileOpen = false,
  onClose,
}: SidebarProps) {
  return (
    <>
      {/* Desktop rail */}
      <aside className="hidden w-[260px] shrink-0 border-r border-white/[0.06] bg-[#080C1A]/80 backdrop-blur-xl lg:flex lg:flex-col">
        <SidebarContent userRole={userRole} />
      </aside>

      {/* Mobile drawer */}
      <div
        className={`fixed inset-0 z-[90] lg:hidden ${
          mobileOpen ? "" : "pointer-events-none"
        }`}
        aria-hidden={!mobileOpen}
      >
        <div
          className={`absolute inset-0 bg-black/70 backdrop-blur-sm transition-opacity duration-200 ${
            mobileOpen ? "opacity-100" : "opacity-0"
          }`}
          onClick={onClose}
        />
        <div
          className={`absolute inset-y-0 left-0 flex w-[280px] max-w-[85vw] flex-col border-r border-white/[0.08] bg-[#080C1A] shadow-[0_30px_80px_-20px_rgba(0,0,0,0.9)] transition-transform duration-300 ${
            mobileOpen ? "translate-x-0" : "-translate-x-full"
          }`}
        >
          <button
            type="button"
            onClick={onClose}
            aria-label="Close navigation"
            className="absolute right-3 top-5 grid h-8 w-8 place-items-center rounded-lg text-slate-400 transition-colors hover:bg-white/[0.06] hover:text-white focus:outline-none focus-visible:ring-2 focus-visible:ring-[#a5b4fc]/70"
          >
            <X className="h-4 w-4" />
          </button>
          <SidebarContent userRole={userRole} onNavigate={onClose} />
        </div>
      </div>
    </>
  );
}
