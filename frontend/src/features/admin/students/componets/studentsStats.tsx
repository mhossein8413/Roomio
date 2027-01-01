import { Users, UserCheck, BedDouble, Clock } from "lucide-react";

interface StudentsStatsProps {
  stats: { total: number; active: number; accommodated: number; waiting: number };
}

export default function StudentsStats({ stats }: StudentsStatsProps) {
  const items = [
    { title: "کل دانشجویان", value: stats.total, icon: Users },
    { title: "فعال در صفحه فعلی", value: stats.active, icon: UserCheck },
    { title: "اسکان‌یافته در صفحه فعلی", value: stats.accommodated, icon: BedDouble },
    { title: "در انتظار اسکان در صفحه فعلی", value: stats.waiting, icon: Clock },
  ];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {items.map((item) => {
        const Icon = item.icon;
        return <div key={item.title} className="rounded-2xl border border-border bg-card p-5">
          <div className="flex items-center justify-between">
            <span className="text-sm text-muted-foreground">{item.title}</span>
            <div className="flex size-10 items-center justify-center rounded-xl bg-primary/10 text-primary"><Icon size={20} /></div>
          </div>
          <p className="mt-4 text-2xl font-bold text-foreground">{item.value.toLocaleString("fa-IR")}</p>
        </div>;
      })}
    </div>
  );
}
