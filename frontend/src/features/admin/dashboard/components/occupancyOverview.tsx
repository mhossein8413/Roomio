import Link from "next/link";
import {  ChevronLeft } from "lucide-react";
import type { OrganizationDashboard } from "../types/dashboard.types";

export default function OccupancyOverview({ dashboard }: { dashboard: OrganizationDashboard }) {
  const { beds, blocks, rooms } = dashboard.infrastructure;
  const rate = Math.max(0, Math.min(100, beds.occupancy_rate_percent || 0));
  return <section className="rounded-2xl border border-border bg-card p-5 sm:p-6">
    <div className="flex items-center justify-between gap-3"><div><h2 className="font-bold text-foreground">وضعیت ظرفیت خوابگاه</h2><p className="mt-1 text-xs text-muted-foreground">آمار کلی زیرساخت مجموعه</p></div><Link href="/admin/buildings" className="flex shrink-0 items-center gap-1 text-xs font-medium text-primary hover:opacity-75">مشاهده جزئیات<ChevronLeft size={16}/></Link></div>
    <div className="mt-6 grid grid-cols-3 gap-3"><div className="rounded-xl bg-card-secondary p-3"><p className="text-xs text-muted-foreground">بلوک‌ها</p><p className="mt-2 text-xl font-bold">{blocks.total.toLocaleString("fa-IR")}</p></div><div className="rounded-xl bg-card-secondary p-3"><p className="text-xs text-muted-foreground">اتاق‌ها</p><p className="mt-2 text-xl font-bold">{rooms.total.toLocaleString("fa-IR")}</p></div><div className="rounded-xl bg-card-secondary p-3"><p className="text-xs text-muted-foreground">تخت‌ها</p><p className="mt-2 text-xl font-bold">{beds.total.toLocaleString("fa-IR")}</p></div></div>
    <div className="mt-7"><div className="mb-3 flex items-center justify-between"><span className="text-sm font-semibold">نرخ اشغال تخت‌ها</span><span className="text-sm font-bold">{rate.toLocaleString("fa-IR",{maximumFractionDigits:2})}٪</span></div><div className="h-3 overflow-hidden rounded-full bg-card-secondary"><div className="h-full rounded-full bg-primary transition-all" style={{width:`${rate}%`}}/></div><div className="mt-3 flex flex-wrap justify-between gap-2 text-xs text-muted-foreground"><span>اشغال‌شده: {beds.occupied.toLocaleString("fa-IR")}</span><span>خالی: {beds.available.toLocaleString("fa-IR")}</span><span>فعال: {(beds.active ?? 0).toLocaleString("fa-IR")}</span></div></div>
  </section>;
}
