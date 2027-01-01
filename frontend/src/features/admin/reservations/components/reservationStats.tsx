
import {
  ClipboardList,
  Clock3,
  CheckCircle2,
  XCircle,
} from "lucide-react";

interface ReservationStatsProps {
  stats: {
    total: number;
    pending: number;
    approved: number;
    rejected: number;
  };
}

const cards = [
  {
    key: "total",
    title: "کل درخواست‌ها",
    icon: ClipboardList,
    color: "text-primary",
    background: "bg-primary/10",
  },
  {
    key: "pending",
    title: "در انتظار بررسی",
    icon: Clock3,
    color: "text-amber-600",
    background: "bg-amber-500/10",
  },
  {
    key: "approved",
    title: "تأیید شده",
    icon: CheckCircle2,
    color: "text-emerald-600",
    background: "bg-emerald-500/10",
  },
  {
    key: "rejected",
    title: "رد شده",
    icon: XCircle,
    color: "text-red-600",
    background: "bg-red-500/10",
  },
] as const;

export default function ReservationStats({
  stats,
}: ReservationStatsProps) {
  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 2xl:grid-cols-4">
      {cards.map((card) => {
        const Icon = card.icon;

        return (
          <div
            key={card.key}
            className="rounded-2xl border border-border bg-card p-4"
          >
            <div className="flex items-center justify-between">
              <p className="text-sm text-muted-foreground">
                {card.title}
              </p>

              <div
                className={`flex size-10 items-center justify-center rounded-xl ${card.background} ${card.color}`}
              >
                <Icon size={20} />
              </div>
            </div>

            <p className="mt-4 text-2xl font-bold text-foreground">
              {stats[card.key].toLocaleString("fa-IR")}
            </p>
          </div>
        );
      })}
    </div>
  );
}
