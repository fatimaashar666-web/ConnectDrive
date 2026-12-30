"use client";

import { useState, type ReactNode } from "react";
import DashboardContent from "@/components/dashboard/dashboard-content";
import DashboardHeader from "@/components/dashboard/dashboard-header";
import DashboardSidebar from "@/components/dashboard/dashboard-sidebar";

type DashboardShellProps = { children: ReactNode };

export default function DashboardShell({ children }: DashboardShellProps) {
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-950 dark:bg-slate-950 dark:text-slate-100">
      <DashboardHeader
        isMenuOpen={isSidebarOpen}
        onMenuToggle={() => setIsSidebarOpen((open) => !open)}
      />
      <div className="relative flex flex-1">
        {isSidebarOpen && (
          <button
            type="button"
            aria-label="Close navigation menu"
            onClick={() => setIsSidebarOpen(false)}
            className="fixed inset-x-0 bottom-0 top-16 z-30 bg-slate-950/40 lg:hidden"
          />
        )}
        <DashboardSidebar
          isOpen={isSidebarOpen}
          onNavigate={() => setIsSidebarOpen(false)}
        />
        <main className="min-w-0 flex-1">
          <DashboardContent>{children}</DashboardContent>
        </main>
      </div>
    </div>
  );
}
