
import {
  BedDouble,
  CheckCircle2,
  Layers3,
  Users,
} from "lucide-react";

import type { BuildingStats as BuildingStatsType } from "../utils/building.helpers";

interface BuildingStatsProps {
  stats: BuildingStatsType;
}

function StatCard({
  title,
  value,
  description,
  icon: Icon,
}: {
  title: string;
  value: string;
  description: string;
  icon: React.ElementType;
}) {
  return (
    <div className="rounded-2xl border border-border bg-card p-4">
      <div className="flex items-center justify-between gap-3">
        <p className="text-sm text-muted-foreground">{title}</p>

        <div className="flex size-10 items-center justify-center rounded-xl bg-primary/10 text-primary">
          <Icon size={20} />
        </div>
      </div>

      <p className="mt-3 text-2xl font-bold text-foreground">{value}</p>
      <p className="mt-1 text-xs text-muted-foreground">{description}</p>
    </div>
  );
}

export default function BuildingStats({ stats }: BuildingStatsProps) {
  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 2xl:grid-cols-4">
      <StatCard
        title="تعداد اتاق‌ها"
        value={stats.roomCount.toLocaleString("fa-IR")}
        description="اتاق ثبت‌شده در این ساختمان"
        icon={Layers3}
      />

      <StatCard
        title="کل ظرفیت"
        value={stats.totalCapacity.toLocaleString("fa-IR")}
        description="ظرفیت کل تخت‌ها"
        icon={BedDouble}
      />

      <StatCard
        title="تخت‌های اشغال‌شده"
        value={stats.occupiedBeds.toLocaleString("fa-IR")}
        description="تعداد ساکنان فعلی"
        icon={Users}
      />

      <StatCard
        title="نرخ اشغال"
        value={`${stats.occupancyRate.toLocaleString("fa-IR")}٪`}
        description="درصد ظرفیت اشغال‌شده"
        icon={CheckCircle2}
      />
    </div>
  );
}
