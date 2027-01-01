"use client";

import { ArrowLeft, MessageCircle, ArrowLeftRight, UserRound } from "lucide-react";
import Link from "next/link";
const actions = [
  { title: "گفتگوی اتاق", description: "هماهنگی با هم‌اتاقی‌ها", icon: MessageCircle, target: "/chat" },
  { title: "درخواست جابه‌جایی", description: "تغییر اتاق یا تخت فعلی", icon: ArrowLeftRight, target: "/relocations" },
  { title: "پروفایل من", description: "اطلاعات شخصی و سبک زندگی", icon: UserRound, target: "/profile" },
] as const;

export default function QuickActions() {
  return (
    <section className="rounded-2xl border border-border bg-card p-4 sm:p-5">
      <h2 className="text-lg font-extrabold">دسترسی سریع</h2>
      <p className="mt-1 text-xs text-muted-foreground">کارهای روزمره خوابگاه</p>
      <ul className="mt-4 grid gap-2.5">
        {actions.map(({ title, description, icon: Icon, target }) => (
          <li key={target}><Link href={target} className="flex min-h-16 w-full items-center gap-3 rounded-xl border border-border p-3 text-start transition-colors hover:bg-card-secondary">
            <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-primary/10 text-primary"><Icon size={20}/></span>
            <span className="min-w-0 flex-1"><strong className="block text-sm">{title}</strong><span className="mt-1 block text-xs text-muted-foreground">{description}</span></span>
            <ArrowLeft size={16} className="shrink-0 text-primary"/>
          </Link></li>
        ))}
      </ul>
    </section>
  );
}
