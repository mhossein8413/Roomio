"use client";
import { ArrowLeft, CheckCircle2, Star, Users } from "lucide-react";
import Link from "next/link";
import type { StudentDashboard } from "../types/dashboard.types";
export default function DashboardSummary({ dashboard }: { dashboard: StudentDashboard }) {
  const residence = dashboard.residence;
  const items = [
    { icon: CheckCircle2, label: "وضعیت اقامت", value: residence ? "فعال" : "بدون اقامت", detail: residence ? "تخصیص اتاق و تخت" : "هنوز اتاقی تخصیص نیافته", target: "/current-room" },
    { icon: Users, label: "هم‌اتاقی‌ها", value: `${residence?.roommates_count ?? 0} نفر`, detail: "هم‌اتاقی‌های فعلی", target: "/current-room" },
    { icon: Star, label: "امتیاز اتاق", value: residence?.room_rating ? `${residence.room_rating.toLocaleString("fa-IR")} از ۵` : "ثبت نشده", detail: `${(residence?.room_rating_count ?? 0).toLocaleString("fa-IR")} نظر ثبت‌شده`, target: "/reviews" },
  ];
  return <section aria-label="اقامت در یک نگاه" className="grid gap-3 sm:grid-cols-3">{items.map(({icon:Icon,label,value,detail,target})=><Link key={label} href={target} className="group flex min-h-25 min-w-0 items-center gap-3 rounded-2xl border border-border bg-card p-4 text-start transition-colors hover:bg-card-secondary xl:gap-4 xl:p-5"><span className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-primary/10 text-primary"><Icon size={21}/></span><span className="min-w-0 flex-1"><span className="block text-sm text-muted-foreground">{label}</span><strong className="mt-1 block text-lg leading-snug">{value}</strong><span className="mt-1 block text-xs text-muted-foreground">{detail}</span></span><ArrowLeft size={15} className="shrink-0 text-primary"/></Link>)}</section>;
}
