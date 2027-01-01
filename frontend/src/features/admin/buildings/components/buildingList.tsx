
import { Building2, Plus } from "lucide-react";

import type { Building, Room } from "../types/building.types";

interface BuildingListProps {
  buildings: Building[];
  rooms: Room[];
  selectedBuildingId: string;
  onSelect: (id: string) => void;
  onCreate: () => void;
}

export default function BuildingList({
  buildings,
  rooms,
  selectedBuildingId,
  onSelect,
  onCreate,
}: BuildingListProps) {
  return (
    <aside className="rounded-2xl border border-border bg-card p-4">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h3 className="font-bold text-foreground">ساختمان‌ها</h3>
          <p className="mt-1 text-xs text-muted-foreground">
            {buildings.length.toLocaleString("fa-IR")} ساختمان ثبت‌شده
          </p>
        </div>

        <Building2 size={21} className="text-muted-foreground" />
      </div>

      <div className="space-y-2">
        {buildings.map((building) => {
          const count = rooms.filter(
            (room) => room.buildingId === building.id,
          ).length;

          const isSelected = building.id === selectedBuildingId;

          return (
            <button
              key={building.id}
              type="button"
              onClick={() => onSelect(building.id)}
              className={`flex w-full items-center gap-3 rounded-xl border p-3 text-right transition-colors ${
                isSelected
                  ? "border-primary/30 bg-primary/10"
                  : "border-transparent hover:bg-card-secondary"
              }`}
            >
              <div
                className={`flex size-10 shrink-0 items-center justify-center rounded-xl ${
                  isSelected
                    ? "bg-primary text-white"
                    : "bg-card-secondary text-muted-foreground"
                }`}
              >
                <Building2 size={20} />
              </div>

              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-semibold text-foreground">
                  {building.name}
                </p>

                <p className="mt-1 text-xs text-muted-foreground">
                  {building.code} · {count.toLocaleString("fa-IR")} اتاق
                </p>
              </div>

              <span
                className={`size-2 shrink-0 rounded-full ${
                  isSelected ? "bg-primary" : "bg-border"
                }`}
              />
            </button>
          );
        })}
      </div>

      <button
        type="button"
        onClick={onCreate}
        className="mt-4 flex h-10 w-full items-center justify-center gap-2 rounded-xl border border-dashed border-border text-sm text-muted-foreground transition-colors hover:border-primary hover:text-primary"
      >
        <Plus size={17} />
        افزودن ساختمان
      </button>
    </aside>
  );
}
