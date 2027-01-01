import { MessageSquareText, Star, TrendingUp } from "lucide-react";

import type { ReviewStats } from "../types/review.types";

type ReviewsStatsProps = {
  stats: ReviewStats;
};

export default function ReviewsStats({ stats }: ReviewsStatsProps) {
  return (
    <section className="grid grid-cols-1 gap-4 sm:grid-cols-2">
      <div className="flex items-center gap-4 rounded-2xl border border-border bg-card p-5 shadow-sm">
        <div className="grid size-12 shrink-0 place-items-center rounded-xl bg-amber-500/10 text-amber-500">
          <Star size={24} className="fill-current" />
        </div>

        <div>
          <p className="text-xs text-muted-foreground">
            میانگین امتیاز دریافتی
          </p>

          <div className="mt-1 flex items-center gap-2">
            <strong className="text-2xl font-extrabold text-foreground">
              {stats.averageRating.toLocaleString("fa-IR")}
            </strong>

            <span className="text-xs text-muted-foreground">از ۵</span>
          </div>
        </div>
      </div>

      <div className="flex items-center gap-4 rounded-2xl border border-border bg-card p-5 shadow-sm">
        <div className="grid size-12 shrink-0 place-items-center rounded-xl bg-primary/10 text-primary">
          <MessageSquareText size={23} />
        </div>

        <div>
          <p className="text-xs text-muted-foreground">تعداد نظرات ثبت‌شده</p>

          <strong className="mt-1 block text-2xl font-extrabold text-foreground">
            {stats.totalReviews.toLocaleString("fa-IR")}
          </strong>
        </div>
      </div>

      <div className="rounded-2xl border border-border bg-card p-5 shadow-sm sm:col-span-2">
        <div className="mb-4 flex items-center gap-2">
          <TrendingUp size={18} className="text-primary" />
          <h2 className="text-sm font-bold text-foreground">توزیع امتیازها</h2>
        </div>

        <div className="space-y-3">
          {([5, 4, 3, 2, 1] as const).map((rating) => {
            const count = stats.ratingDistribution[rating];

            const percentage =
              stats.totalReviews > 0 ? (count / stats.totalReviews) * 100 : 0;

            return (
              <div key={rating} className="flex items-center gap-3">
                <div className="flex w-12 shrink-0 items-center gap-1 text-xs text-foreground">
                  {rating.toLocaleString("fa-IR")}
                  <Star size={12} className="fill-amber-500 text-amber-500" />
                </div>

                <div className="h-2 flex-1 overflow-hidden rounded-full bg-card-secondary">
                  <div
                    className="h-full rounded-full bg-amber-500 transition-all duration-300"
                    style={{ width: `${percentage}%` }}
                  />
                </div>

                <span className="w-8 text-left text-xs text-muted-foreground">
                  {count.toLocaleString("fa-IR")}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
