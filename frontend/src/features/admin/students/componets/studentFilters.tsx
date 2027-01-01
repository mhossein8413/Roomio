
import { Search, SlidersHorizontal, X } from "lucide-react";

import type {
  StudentStatus,
  AccommodationStatus,
  StudentGender,
} from "../types/student.types";

interface Props {
  search: string;
  statusFilter: StudentStatus | "all";
  accommodationFilter: AccommodationStatus | "all";
  genderFilter: StudentGender | "all";

  onSearchChange: (value: string) => void;
  onStatusChange: (value: StudentStatus | "all") => void;
  onAccommodationChange: (value: AccommodationStatus | "all") => void;
  onGenderChange: (value: StudentGender | "all") => void;
}

const selectClass =
  "h-11 w-full rounded-xl border border-border bg-background px-3 text-sm text-foreground outline-none focus:border-primary";

export default function StudentFilters({
  search,
  statusFilter,
  accommodationFilter,
  genderFilter,
  onSearchChange,
  onStatusChange,
  onAccommodationChange,
  onGenderChange,
}: Props) {
  const hasFilters =
    search ||
    statusFilter !== "all" ||
    accommodationFilter !== "all" ||
    genderFilter !== "all";

  function resetFilters() {
    onSearchChange("");
    onStatusChange("all");
    onAccommodationChange("all");
    onGenderChange("all");
  }

  return (
    <div className="space-y-4 border-b border-border p-4">
      <div className="flex items-center gap-2">
        <SlidersHorizontal size={18} className="text-primary" />
        <h3 className="text-sm font-semibold text-foreground">
          جستجو و فیلتر دانشجویان
        </h3>
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <div className="relative sm:col-span-2 xl:col-span-1">
          <Search
            size={18}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground"
          />
          <input
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="نام، شماره دانشجویی یا تماس..."
            className="h-11 w-full rounded-xl border border-border bg-background pr-10 pl-3 text-sm text-foreground outline-none focus:border-primary"
          />
        </div>

        <select
          value={statusFilter}
          onChange={(e) =>
            onStatusChange(e.target.value as StudentStatus | "all")
          }
          className={selectClass}
        >
          <option value="all">تمام وضعیت‌ها</option>
          <option value="active">فعال</option>
          <option value="inactive">غیرفعال</option>
          <option value="suspended">تعلیق شده</option>
        </select>

        <select
          value={accommodationFilter}
          onChange={(e) =>
            onAccommodationChange(
              e.target.value as AccommodationStatus | "all",
            )
          }
          className={selectClass}
        >
          <option value="all">تمام وضعیت‌های اسکان</option>
          <option value="accommodated">اسکان یافته</option>
          <option value="waiting">در انتظار اسکان</option>
          <option value="not-accommodated">بدون اسکان</option>
        </select>

        <select
          value={genderFilter}
          onChange={(e) =>
            onGenderChange(e.target.value as StudentGender | "all")
          }
          className={selectClass}
        >
          <option value="all">تمام جنسیت‌ها</option>
          <option value="male">مرد</option>
          <option value="female">زن</option>
        </select>
      </div>

      {hasFilters && (
        <button
          type="button"
          onClick={resetFilters}
          className="inline-flex items-center gap-1 text-xs text-muted-foreground transition hover:text-primary"
        >
          <X size={14} />
          پاک کردن فیلترها
        </button>
      )}
    </div>
  );
}
