
import { Search } from "lucide-react";

interface RoomFiltersProps {
  search: string;
  floorFilter: string;
  statusFilter: string;
  floorCount: number;
  onSearchChange: (value: string) => void;
  onFloorChange: (value: string) => void;
  onStatusChange: (value: string) => void;
}

export default function RoomFilters({
  search,
  floorFilter,
  statusFilter,
  floorCount,
  onSearchChange,
  onFloorChange,
  onStatusChange,
}: RoomFiltersProps) {
  return (
    <div className="grid grid-cols-1 gap-3 border-b border-border p-4 sm:grid-cols-3">
      <div className="relative">
        <Search
          size={17}
          className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground"
        />

        <input
          value={search}
          onChange={(event) => onSearchChange(event.target.value)}
          placeholder="جستجوی شماره اتاق..."
          className="h-10 w-full rounded-xl border border-border bg-background pr-9 pl-3 text-sm text-foreground outline-none focus:border-primary"
        />
      </div>

      <select
        value={floorFilter}
        onChange={(event) => onFloorChange(event.target.value)}
        className="h-10 rounded-xl border border-border bg-background px-3 text-sm text-foreground outline-none focus:border-primary"
      >
        <option value="all">همه طبقات</option>

        {Array.from({ length: floorCount }, (_, index) => index + 1).map(
          (floor) => (
            <option key={floor} value={floor}>
              طبقه {floor.toLocaleString("fa-IR")}
            </option>
          ),
        )}
      </select>

      <select
        value={statusFilter}
        onChange={(event) => onStatusChange(event.target.value)}
        className="h-10 rounded-xl border border-border bg-background px-3 text-sm text-foreground outline-none focus:border-primary"
      >
        <option value="all">همه وضعیت‌ها</option>
        <option value="available">دارای ظرفیت</option>
        <option value="full">تکمیل ظرفیت</option>
        <option value="maintenance">در حال تعمیر</option>
      </select>
    </div>
  );
}
