"use client";

import { useStudentDashboard } from "../hooks/useStudentDashboard";
import DashboardWelcome from "./dashboardWelcome";
import DashboardSummary from "./dashboardSummary";
import ResidenceOverview from "./residenceOverview";
import QuickActions from "./quickActions";

export default function StudentDashboardPage() {
  const { dashboard, loading, error, refresh } = useStudentDashboard();

  if (loading && !dashboard)
    return (
      <div className="rounded-2xl border border-border bg-card p-12 text-center text-sm text-muted-foreground">
        در حال دریافت اطلاعات داشبورد...
      </div>
    );
  if (error && !dashboard)
    return (
      <div
        role="alert"
        className="rounded-2xl border border-red-500/20 bg-red-500/5 p-5 text-sm text-red-600"
      >
        {error}
        <button type="button" onClick={refresh} className="ms-3 underline">
          تلاش مجدد
        </button>
      </div>
    );
  if (!dashboard)
    return (
      <div className="rounded-2xl border border-border bg-card p-8 text-center text-sm text-muted-foreground">
        اطلاعاتی برای نمایش وجود ندارد.
      </div>
    );

  return (
    <div className="mx-auto w-full max-w-[1600px] space-y-5 sm:space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <span className="text-xs font-medium text-primary">پنل دانشجویی</span>
          <h2 className="mt-1 text-2xl font-extrabold text-foreground">
            داشبورد
          </h2>
        </div>
        <button
          type="button"
          onClick={refresh}
          disabled={loading}
          className="inline-flex min-h-10 items-center gap-2 rounded-xl border border-border px-4 text-sm transition-colors hover:bg-card-secondary disabled:opacity-50"
        >
          بروزرسانی
        </button>
      </div>
      {error && (
        <p
          role="alert"
          className="rounded-xl border border-red-500/20 bg-red-500/5 p-3 text-sm text-red-600"
        >
          {error}
        </p>
      )}
      <DashboardWelcome name={dashboard.student.name} />
      <DashboardSummary dashboard={dashboard} />
      <div className="grid gap-2 sm:grid-cols-2">
        <ResidenceOverview dashboard={dashboard} />
        <QuickActions />
      </div>
      <p className="flex items-start gap-2 border-t border-border pt-4 text-xs leading-6 text-muted-foreground">
        اطلاعات این صفحه مستقیماً از سرویس‌های حساب کاربری و اقامت شما دریافت می‌شود.
      </p>
    </div>
  );
}
