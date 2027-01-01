import type { LucideIcon } from "lucide-react";
export interface DashboardStat {
  title: string; value: string; description: string; icon: LucideIcon;
  color: "blue" | "green" | "purple" | "orange" | "rose";
}
export default function DashboardStatCard({ stat }: { stat: DashboardStat }) {
  const Icon = stat.icon;
  const colorClasses = {
    blue: "bg-blue-500/10 text-blue-600 dark:text-blue-400",
    green: "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400",
    purple: "bg-violet-500/10 text-violet-600 dark:text-violet-400",
    orange: "bg-orange-500/10 text-orange-600 dark:text-orange-400",
    rose: "bg-rose-500/10 text-rose-600 dark:text-rose-400",
  };
  return <article className="rounded-2xl border border-border bg-card p-5 transition-shadow hover:shadow-sm">
    <div className="flex items-start justify-between gap-3"><div className="min-w-0"><p className="text-sm text-muted-foreground">{stat.title}</p><strong className="mt-3 block text-2xl font-bold text-foreground">{stat.value}</strong></div><div className={`flex size-11 shrink-0 items-center justify-center rounded-xl ${colorClasses[stat.color]}`}><Icon size={21}/></div></div>
    <p className="mt-4 text-xs text-muted-foreground">{stat.description}</p>
  </article>;
}
