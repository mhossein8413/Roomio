interface TransferStatsData {
  total: number;
  pending: number;
  approved: number;
  rejected: number;
}

interface Props {
  stats: TransferStatsData;
}

const statItems = [
  {
    key: "total",
    label: "کل درخواست‌ها",
    color: "text-primary",
  },
  {
    key: "pending",
    label: "در انتظار بررسی",
    color: "text-amber-600",
  },
  {
    key: "approved",
    label: "تأیید شده",
    color: "text-green-600",
  },
  {
    key: "rejected",
    label: "رد شده",
    color: "text-red-600",
  },
] as const;

export default function TransferStats({ stats }: Props) {
  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      {statItems.map((item) => (
        <div
          key={item.key}
          className="rounded-xl border border-border bg-card p-4"
        >
          <p className="text-sm text-muted-foreground">{item.label}</p>

          <p className={`mt-2 text-2xl font-bold ${item.color}`}>
            {stats[item.key]}
          </p>
        </div>
      ))}
    </div>
  );
}