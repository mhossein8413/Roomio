"use client";
import Link from "next/link";
import {
  Plus,
  Building2,
  BedDouble,
  ArrowLeftRight,
  MessageSquareText,
  Users,
  RefreshCw,
} from "lucide-react";
import { useAdminDashboard } from "../hooks/useAdminDashboard";
import DashboardStatCard, { type DashboardStat } from "./dashboardStatCard";
import OccupancyOverview from "./occupancyOverview";
import QuickActions from "./quickActions";

export default function AdminDashboardPage() {
  const { dashboard, loading, error, refresh } = useAdminDashboard();
  const stats: DashboardStat[] = dashboard
    ? [
        {
          title: "کل دانشجویان",
          value: dashboard.students.total_registered.toLocaleString("fa-IR"),
          description: `${dashboard.students.active.toLocaleString("fa-IR")} دانشجوی فعال`,
          icon: Users,
          color: "green",
        },
        {
          title: "کل ساختمان‌ها / بلوک‌ها",
          value: dashboard.infrastructure.blocks.total.toLocaleString("fa-IR"),
          description: `${dashboard.infrastructure.blocks.active ?? 0} بلوک فعال`,
          icon: Building2,
          color: "blue",
        },
        {
          title: "کل اتاق‌ها",
          value: dashboard.infrastructure.rooms.total.toLocaleString("fa-IR"),
          description: `${dashboard.infrastructure.rooms.active ?? 0} اتاق فعال`,
          icon: BedDouble,
          color: "purple",
        },
        {
          title: "درخواست جابه‌جایی در انتظار",
          value: dashboard.relocation_requests.pending.toLocaleString("fa-IR"),
          description: `${dashboard.relocation_requests.waiting_for_student.toLocaleString("fa-IR")} در انتظار پاسخ دانشجو`,
          icon: ArrowLeftRight,
          color: "orange",
        },
        {
          title: "نظرات در انتظار",
          value: dashboard.reviews.pending_total.toLocaleString("fa-IR"),
          description: `${dashboard.reviews.published_room_count.toLocaleString("fa-IR")} نظر اتاق منتشرشده`,
          icon: MessageSquareText,
          color: "rose",
        },
      ]
    : [];
  return (
    <div className="mx-auto w-full max-w-[1600px] space-y-6">
      <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <span className="text-xs font-medium text-primary">
            مدیریت سامانه
          </span>
          <h2 className="mt-2 text-2xl font-bold text-foreground">
            نمای کلی خوابگاه
          </h2>
          <p className="mt-2 text-sm text-muted-foreground">
            {dashboard?.organization.name ??
              "وضعیت کلی ساختمان‌ها، دانشجویان و درخواست‌های خوابگاه"}
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={refresh}
            disabled={loading}
            className="inline-flex h-11 items-center gap-2 rounded-xl border border-border px-4 text-sm disabled:opacity-50"
          >
            <RefreshCw size={16} />
            بروزرسانی
          </button>
          <Link
            href="/admin/buildings"
            className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-primary px-4 text-sm font-medium text-white transition-opacity hover:opacity-90"
          >
            <Plus size={18} />
            افزودن ساختمان یا اتاق
          </Link>
        </div>
      </section>
      {error && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-red-500/20 bg-red-500/5 p-4 text-sm text-red-600"
        >
          <span>{error}</span>
          <button type="button" onClick={refresh} className="underline">
            تلاش مجدد
          </button>
        </div>
      )}
      {loading && !dashboard ? (
        <div className="rounded-2xl border border-border bg-card p-12 text-center text-sm text-muted-foreground">
          در حال دریافت اطلاعات داشبورد...
        </div>
      ) : dashboard ? (
        <>
          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
            {stats.map((stat) => (
              <DashboardStatCard key={stat.title} stat={stat} />
            ))}
          </section>
          <section className="grid grid-cols-1 gap-5 xl:grid-cols-[1.5fr_1fr]">
            <OccupancyOverview dashboard={dashboard} />
            <QuickActions />
          </section>
          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {[
              ["رزروهای در انتظار", dashboard.reservations.pending],
              ["رزروهای تأییدشده", dashboard.reservations.approved],
              ["رزروهای تکمیل‌شده", dashboard.reservations.completed],
              ["وظایف معوق", dashboard.tasks.overdue],
            ].map(([label, value]) => (
              <div
                key={label}
                className="rounded-xl border border-border bg-card p-4"
              >
                <p className="text-sm text-muted-foreground">{label}</p>
                <p className="mt-2 text-2xl font-bold">
                  {Number(value).toLocaleString("fa-IR")}
                </p>
              </div>
            ))}
          </section>
        </>
      ) : !error ? (
        <div className="rounded-xl border border-border p-8 text-center text-sm text-muted-foreground">
          اطلاعاتی برای نمایش وجود ندارد.
        </div>
      ) : null}
    </div>
  );
}
