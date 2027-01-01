
import {
  MessageSquare,
  Star,
  Eye,
  Clock,
  EyeOff,
} from "lucide-react";

interface ReviewStatsProps {
  stats: {
    total: number;
    average: number;
    published: number;
    pending: number;
    hidden: number;
  };
}

export default function ReviewStats({ stats }: ReviewStatsProps) {
  const items = [
    {
      label: "کل نظرات",
      value: stats.total,
      icon: MessageSquare,
    },
    {
      label: "منتشر شده",
      value: stats.published,
      icon: Eye,
    },
    {
      label: "در انتظار بررسی",
      value: stats.pending,
      icon: Clock,
    },
    {
      label: "مخفی شده",
      value: stats.hidden,
      icon: EyeOff,
    },
    { label: "میانگین امتیاز", value: stats.average.toFixed(1), icon: Star },
  ];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
      {items.map((item) => {
        const Icon = item.icon;

        return (
          <div
            key={item.label}
            className="rounded-2xl border border-border bg-card p-5"
          >
            <div className="flex items-center justify-between">
              <span className="text-sm text-muted-foreground">
                {item.label}
              </span>

              <Icon size={20} className="text-primary" />
            </div>

            <p className="mt-4 text-2xl font-bold text-foreground">
              {item.value}
            </p>
          </div>
        );
      })}
    </div>
  );
}
