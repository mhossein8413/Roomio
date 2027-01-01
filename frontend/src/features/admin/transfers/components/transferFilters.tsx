
"use client";

import { Search, SlidersHorizontal } from "lucide-react";

import type { TransferStatus } from "../types/transfer.types";

interface Props {
  search: string;
  statusFilter: TransferStatus | "all";
  onSearchChange: (value: string) => void;
  onStatusChange: (value: TransferStatus | "all") => void;
}

export default function TransferFilters({
  search,
  statusFilter,
  onSearchChange,
  onStatusChange,
}: Props) {
  return (
    <div className="flex flex-col gap-3 p-4 lg:flex-row">
      <div className="relative flex-1">
        <Search
          size={18}
          className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground"
        />

        <input
          value={search}
          onChange={(event) => onSearchChange(event.target.value)}
          placeholder="جستجوی نام دانشجو، شماره دانشجویی یا اتاق..."
          className="h-11 w-full rounded-xl border border-border bg-background pr-10 pl-4 text-sm text-foreground outline-none focus:border-primary"
        />
      </div>

      <div className="relative">
        <SlidersHorizontal
          size={16}
          className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground"
        />

        <select
          value={statusFilter}
          onChange={(event) =>
            onStatusChange(event.target.value as TransferStatus | "all")
          }
          className="h-11 min-w-44 rounded-xl border border-border bg-background pr-9 pl-4 text-sm text-foreground outline-none focus:border-primary"
        >
          <option value="all">تمام درخواست‌ها</option>
          <option value="pending">در انتظار بررسی</option>
          <option value="approved">تأیید شده</option>
          <option value="rejected">رد شده</option>
        </select>
      </div>
    </div>
  );
}
