
import AuthGate from "@/src/components/providers/authGate";
import DashboardShell from "@/src/components/layouts/dashboardShell";

export default function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <AuthGate>
      <DashboardShell variant="admin">{children}</DashboardShell>
    </AuthGate>
  );
}
