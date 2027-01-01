"use client";

import { useState } from "react";

import Header from "./header/components";
import Sidebar from "./sidebar";

interface DashboardShellProps {
  children: React.ReactNode;
  variant: "student" | "admin";
}

export default function DashboardShell({
  children,
  variant,
}: DashboardShellProps) {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <div
      dir="rtl"
      className="flex h-dvh w-full overflow-hidden bg-[linear-gradient(135deg,rgba(56,132,255,0.35)_0%,rgba(56,132,255,0.12)_25%,transparent_45%),linear-gradient(135deg,rgba(217,243,240,0.64),transparent_38%),linear-gradient(315deg,rgba(205,217,232,0.55),transparent_40%)] bg-background"
    >
      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        variant={variant}
      />

      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <Header onMenuClick={() => setSidebarOpen(true)} />

        <main className="min-h-0 flex-1 overflow-y-auto p-4 sm:p-6 lg:p-8">
          {children}
        </main>
      </div>
    </div>
  );
}
