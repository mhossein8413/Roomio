
import { Search, SlidersHorizontal } from "lucide-react";

import type {
  ReservationFilters as Filters,
  ReservationStatus,
} from "../types/reservation.types";

interface ReservationFiltersProps {
  filters: Filters;
  onChange: (values: Partial<Filters>) => void;
}

export default function ReservationFilters({
  filters,
  onChange,
}: ReservationFiltersProps) {
  return (
    <div className="grid grid-cols-1 gap-3 border-b border-border p-4 lg:grid-cols-[minmax(0,1fr)_220px]">
      <div className="relative">
        <Search
          size={17}
          className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground"
        />

        <input
          value={filters.search}
          onChange={(event) =>
            onChange({ search: event.target.value })
          }
          placeholder="جستجوی نام، شماره دانشجویی یا کد درخواست..."
          className="h-11 w-full rounded-xl border border-border bg-background pr-10 pl-3 text-sm text-foreground outline-none focus:border-primary"
        />
      </div>

      <div className="relative">
        <SlidersHorizontal
          size={15}
          className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground"
        />

        <select
          value={filters.status}
          onChange={(event) =>
            onChange({
              status: event.target.value as ReservationStatus | "all",
            })
          }
          className="h-11 w-full appearance-none rounded-xl border border-border bg-background px-3 pr-9 text-sm text-foreground outline-none focus:border-primary"
        >
          <option value="all">همه وضعیت‌ها</option>
          <option value="pending">در انتظار بررسی</option>
          <option value="approved">تأیید شده</option>
          <option value="rejected">رد شده</option>
          <option value="cancelled">لغو شده</option>
          <option value="completed">تکمیل شده</option>
        </select>
      </div>


    </div>
  );
}
