"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Sidebar, DashboardNavbar } from "@/components/layout";
import { useAuthStore } from "@/store/authStore";

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const router = useRouter();
  const { user, isHydrating, hydrateFromServer } = useAuthStore();
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  // Rehydrate user state from server on mount (cookie is sent automatically)
  useEffect(() => {
    if (!user) {
      hydrateFromServer().then(() => {
        const { user: hydratedUser } = useAuthStore.getState();
        if (!hydratedUser) {
          router.push("/login");
        }
      });
    }
  }, []);

  // Show loading while hydrating
  if (isHydrating || !user) {
    return (
      <div className="flex h-screen items-center justify-center bg-[#070B1A]">
        <div className="flex items-center gap-3 text-slate-400">
          <span className="h-5 w-5 animate-spin rounded-full border-2 border-white/15 border-t-[#a5b4fc]" />
          <span className="text-sm">Loading workspace…</span>
        </div>
      </div>
    );
  }

  const userRole = user.role || "agent";

  return (
    <div className="relative flex h-screen overflow-hidden bg-[#070B1A] text-slate-200">
      {/* Ambient background glow */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute -left-40 top-0 h-[420px] w-[420px] rounded-full bg-[#635bff]/10 blur-[120px]" />
        <div className="absolute -bottom-24 right-0 h-[380px] w-[380px] rounded-full bg-[#22d3ee]/[0.06] blur-[120px]" />
      </div>

      <div className="relative z-10 flex h-full w-full overflow-hidden">
        <Sidebar
          userRole={userRole}
          mobileOpen={mobileNavOpen}
          onClose={() => setMobileNavOpen(false)}
        />
        <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
          <DashboardNavbar onMenuClick={() => setMobileNavOpen(true)} />
          <main className="flex-1 overflow-y-auto px-4 py-6 sm:px-6 lg:px-8">
            <div className="mx-auto max-w-7xl">{children}</div>
          </main>
        </div>
      </div>
    </div>
  );
}
