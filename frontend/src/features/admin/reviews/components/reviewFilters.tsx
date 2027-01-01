
"use client";

import { Search } from "lucide-react";

import type {
  ReviewStatusFilter,
  ReviewSortOption,
  ReviewTypeFilter,
} from "../types/review.types";

interface Props {
  search: string;
  statusFilter: ReviewStatusFilter;
  ratingFilter: string;
  typeFilter: ReviewTypeFilter;
  sortBy: ReviewSortOption;

  onSearchChange: (value: string) => void;
  onStatusChange: (value: ReviewStatusFilter) => void;
  onRatingChange: (value: string) => void;
  onTypeChange: (value: ReviewTypeFilter) => void;
  onSortChange: (value: ReviewSortOption) => void;
}

const selectClass =
  "h-11 rounded-xl border border-border bg-background px-3 text-sm text-foreground outline-none focus:border-primary";

export default function ReviewFilters({
  search,
  statusFilter,
  ratingFilter,
  typeFilter,
  sortBy,
  onSearchChange,
  onStatusChange,
  onRatingChange,
  onTypeChange,
  onSortChange,
}: Props) {
  return (
    <div className="flex flex-col gap-3 p-4 lg:flex-row lg:items-center">
      <div className="relative min-w-0 flex-1">
        <Search
          size={18}
          className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground"
        />

        <input
          value={search}
          onChange={(event) => onSearchChange(event.target.value)}
          placeholder="جستجو نام دانشجو، شماره دانشجویی یا اتاق..."
          className="h-11 w-full rounded-xl border border-border bg-background pr-10 pl-4 text-sm text-foreground outline-none focus:border-primary"
        />
      </div>

      <div className="flex flex-wrap gap-2">
        <select
          value={statusFilter}
          onChange={(event) =>
            onStatusChange(event.target.value as ReviewStatusFilter)
          }
          className={selectClass}
        >
          <option value="all">همه وضعیت‌ها</option>
          <option value="published">منتشر شده</option>
          <option value="pending">در انتظار بررسی</option>
          <option value="hidden">مخفی شده</option>
        </select>

        <select
          value={ratingFilter}
          onChange={(event) => onRatingChange(event.target.value)}
          className={selectClass}
        >
          <option value="all">همه امتیازها</option>
          {[5, 4, 3, 2, 1].map((rating) => (
            <option key={rating} value={rating}>
              {rating} ستاره
            </option>
          ))}
        </select>

        <select
          value={sortBy}
          onChange={(event) =>
            onSortChange(event.target.value as ReviewSortOption)
          }
          className={selectClass}
        >
          <option value="newest">جدیدترین</option>
          <option value="oldest">قدیمی‌ترین</option>
          <option value="highest">بیشترین امتیاز</option>
          <option value="lowest">کمترین امتیاز</option>
        </select>
        <select
  value={typeFilter}
  onChange={(event) =>
    onTypeChange(event.target.value as ReviewTypeFilter)
  }
  className={selectClass}
>
  <option value="all">همه انواع</option>
  <option value="room">نظرات اتاق</option>
  <option value="person">نظرات شخص</option>
</select>
      </div>
    </div>
  );
}
