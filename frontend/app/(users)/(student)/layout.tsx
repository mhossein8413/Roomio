"use client";

import DashboardShell from "@/src/components/layouts/dashboardShell";
import { RequestsProvider } from "@/src/features/student/requests/context/requestsContext";
import AuthGate from "@/src/components/providers/authGate";


export default function UserLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <AuthGate>
      <RequestsProvider>
        <DashboardShell variant="student">{children}</DashboardShell>
      </RequestsProvider>
    </AuthGate>
  );
}
