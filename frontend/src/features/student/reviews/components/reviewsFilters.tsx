
import { Filter, RotateCcw } from "lucide-react";

import type { ReviewFilters } from "../types/review.types";

type ReviewsFiltersProps = {
  filters: ReviewFilters;
  onRatingChange: (rating: ReviewFilters["rating"]) => void;
  onSortChange: (sort: ReviewFilters["sort"]) => void;
  onReset: () => void;
};

export default function ReviewsFilters({
  filters,
  onRatingChange,
  onSortChange,
  onReset,
}: ReviewsFiltersProps) {
  return (
    <section className="flex flex-col gap-3 rounded-2xl border border-border bg-card p-4 shadow-sm sm:flex-row sm:items-center sm:justify-between">
      <div className="flex items-center gap-2">
        <Filter size={17} className="text-primary" />
        <span className="text-sm font-bold text-foreground">
          فیلتر نظرات
        </span>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <select
          value={filters.rating}
          onChange={(event) =>
            onRatingChange(event.target.value as ReviewFilters["rating"])
          }
          className="h-10 min-w-32 rounded-xl border border-border bg-card-secondary px-3 text-xs text-foreground outline-none focus:border-primary"
          aria-label="فیلتر بر اساس امتیاز"
        >
          <option value="all">همه امتیازها</option>
          <option value="5">۵ ستاره</option>
          <option value="4">۴ ستاره</option>
          <option value="3">۳ ستاره</option>
          <option value="2">۲ ستاره</option>
          <option value="1">۱ ستاره</option>
        </select>

        <select
          value={filters.sort}
          onChange={(event) =>
            onSortChange(event.target.value as ReviewFilters["sort"])
          }
          className="h-10 min-w-36 rounded-xl border border-border bg-card-secondary px-3 text-xs text-foreground outline-none focus:border-primary"
          aria-label="مرتب‌سازی نظرات"
        >
          <option value="newest">جدیدترین</option>
          <option value="oldest">قدیمی‌ترین</option>
          <option value="highest">بیشترین امتیاز</option>
          <option value="lowest">کمترین امتیاز</option>
        </select>

        <button
          type="button"
          onClick={onReset}
          className="flex h-10 items-center gap-1.5 rounded-xl border border-border px-3 text-xs text-muted-foreground transition hover:bg-card-secondary hover:text-primary"
        >
          <RotateCcw size={14} />
          پاک کردن فیلترها
        </button>
      </div>
    </section>
  );
}
