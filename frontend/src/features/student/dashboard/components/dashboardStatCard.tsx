import type { LucideIcon } from "lucide-react";

export interface DashboardStat {
  title: string;
  value: string;
  description: string;
  icon: LucideIcon;
}

export default function DashboardStatCard({ stat }: { stat: DashboardStat }) {
  const Icon = stat.icon;
  return (
    <article className="flex min-h-28 items-center gap-3 rounded-2xl border border-border bg-card p-4 transition-colors hover:bg-card-secondary sm:p-5">
      <span className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-primary/10 text-primary"><Icon size={21}/></span>
      <div className="min-w-0">
        <p className="text-sm text-muted-foreground">{stat.title}</p>
        <strong className="mt-1 block text-xl font-extrabold text-foreground">{stat.value}</strong>
        <p className="mt-1 text-xs text-muted-foreground">{stat.description}</p>
      </div>
    </article>
  );
}
