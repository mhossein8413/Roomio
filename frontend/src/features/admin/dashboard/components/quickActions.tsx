import Link from "next/link";

import {
  Building2,
  ArrowLeftRight,
  UserRound,
  ChevronLeft,
} from "lucide-react";

export const quickActions = [
  {
    title: "افزودن ساختمان یا اتاق",
    description: "مدیریت ساختمان‌ها و ظرفیت اتاق‌ها",
    href: "/admin/buildings",
    icon: Building2,
    color: "text-emerald-600 bg-emerald-500/10",
  },
  {
    title: "بررسی درخواست‌ها",
    description: "مشاهده درخواست‌های جابه‌جایی",
    href: "/admin/transfers",
    icon: ArrowLeftRight,
    color: "text-orange-600 bg-orange-500/10",
  },
  {
    title: "جستجوی دانشجو",
    description: "مشاهده اطلاعات و وضعیت تخصیص",
    href: "/admin/students",
    icon: UserRound,
    color: "text-blue-600 bg-blue-500/10",
  },
];

export default function QuickActions() {
  return (
    <section className="rounded-2xl border border-border bg-card p-5 sm:p-6">
      <div>
        <h2 className="font-bold text-foreground">دسترسی سریع</h2>

        <p className="mt-1 text-xs text-muted-foreground">
          عملیات پرکاربرد مدیریت خوابگاه
        </p>
      </div>

      <div className="mt-5 space-y-2">
        {quickActions.map((action) => {
          const Icon = action.icon;

          return (
            <Link
              key={action.href}
              href={action.href}
              className="group flex items-center gap-3 rounded-xl p-3 transition-colors hover:bg-card-secondary"
            >
              <div
                className={`flex size-10 shrink-0 items-center justify-center rounded-xl ${action.color}`}
              >
                <Icon size={19} />
              </div>

              <div className="min-w-0 flex-1">
                <p className="text-sm font-semibold text-foreground">
                  {action.title}
                </p>

                <p className="mt-1 text-xs text-muted-foreground">
                  {action.description}
                </p>
              </div>

              <ChevronLeft
                size={17}
                className="shrink-0 text-muted-foreground transition-transform group-hover:-translate-x-1"
              />
            </Link>
          );
        })}
      </div>
    </section>
  );
}
