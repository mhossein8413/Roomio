
import { Building2, Pencil, Plus, Trash2 } from "lucide-react";

import type { Building } from "../types/building.types";
import type { BuildingStats as BuildingStatsType } from "../utils/building.helpers";

import BuildingStats from "./buildingStats";

interface BuildingOverviewProps {
  building: Building;
  stats: BuildingStatsType;
  onEdit: () => void;
  onDelete: () => void;
  onCreateRoom: () => void;
}

export default function BuildingOverview({
  building,
  stats,
  onEdit,
  onDelete,
  onCreateRoom,
}: BuildingOverviewProps) {
  return (
    <section className="space-y-5">
      <div className="rounded-2xl border border-border bg-card p-5 sm:p-6">
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
          <div className="flex items-center gap-3">
            <div className="flex size-12 shrink-0 items-center justify-center rounded-xl bg-primary/10 text-primary">
              <Building2 size={24} />
            </div>

            <div className="min-w-0">
              <h3 className="truncate text-lg font-bold text-foreground">
                {building.name}
              </h3>

              <p className="mt-1 text-xs text-muted-foreground">
                {building.code} · {building.floors.toLocaleString("fa-IR")} طبقه
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`rounded-full px-3 py-1.5 text-xs font-medium ${
                building.status === "active"
                  ? "bg-emerald-500/10 text-emerald-600"
                  : "bg-muted text-muted-foreground"
              }`}
            >
              {building.status === "active" ? "فعال" : "غیرفعال"}
            </span>

            <button
              type="button"
              onClick={onEdit}
              className="inline-flex h-9 items-center gap-2 rounded-lg border border-border px-3 text-xs text-foreground hover:bg-card-secondary"
            >
              <Pencil size={15} />
              ویرایش
            </button>

            <button
              type="button"
              onClick={onDelete}
              className="inline-flex h-9 items-center gap-2 rounded-lg border border-red-500/20 px-3 text-xs text-red-600 hover:bg-red-500/10"
            >
              <Trash2 size={15} />
              حذف
            </button>

            <button
              type="button"
              onClick={onCreateRoom}
              className="inline-flex h-9 items-center gap-2 rounded-lg bg-primary px-3 text-xs font-medium text-white hover:opacity-90"
            >
              <Plus size={15} />
              اتاق جدید
            </button>
          </div>
        </div>

        <div className="mt-6">
          <BuildingStats stats={stats} />
        </div>
      </div>

      <div className="rounded-2xl border border-border bg-card p-5">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-sm font-bold text-foreground">
            میزان اشغال ساختمان
          </h3>

          <span className="text-sm font-bold text-primary">
            {stats.occupancyRate.toLocaleString("fa-IR")}٪
          </span>
        </div>

        <div
          className="h-3 overflow-hidden rounded-full bg-card-secondary"
          role="progressbar"
          aria-valuenow={stats.occupancyRate}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label="درصد اشغال ساختمان"
        >
          <div
            className="h-full rounded-full bg-primary transition-all"
            style={{ width: `${stats.occupancyRate}%` }}
          />
        </div>
      </div>
    </section>
  );
}
