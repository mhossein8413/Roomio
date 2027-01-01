
import { CalendarDays, Star, UserRound } from "lucide-react";

import type { Review } from "../types/review.types";
import { formatReviewDate } from "../utils/review.utils";
import Image from "next/image";

type ReviewCardProps = {
  review: Review;
};

export default function ReviewCard({ review }: ReviewCardProps) {
  return (
    <article className="rounded-2xl border border-border bg-card p-4 shadow-sm transition hover:border-primary/30 sm:p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3">
          <div className="grid size-11 shrink-0 place-items-center overflow-hidden rounded-xl bg-primary/10 text-primary">
            {review.author.avatarUrl ? (
<div className="relative size-full overflow-hidden">
  <Image
    src={review.author.avatarUrl}
    alt={review.author.fullName}
    fill
    unoptimized
    sizes="100vw"
    className="object-cover"
  />
</div>
            ) : (
              <UserRound size={21} />
            )}
          </div>

          <div className="min-w-0">
            <h3 className="truncate text-sm font-bold text-foreground">
              {review.author.fullName}
            </h3>

            <p className="mt-1 text-xs text-muted-foreground">
              {review.context.title}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-1 rounded-lg bg-amber-500/10 px-2.5 py-1.5 text-xs font-bold text-amber-600 dark:text-amber-400">
          {review.rating.toLocaleString("fa-IR")}
          <Star size={14} className="fill-current" />
        </div>
      </div>

      <div className="my-4 flex flex-wrap items-center gap-2 text-[11px] text-muted-foreground">
        <span className="flex items-center gap-1">
          <CalendarDays size={13} />
          {formatReviewDate(review.createdAt)}
        </span>

        <span className="size-1 rounded-full bg-border" />

        <span>{review.context.description}</span>
      </div>

      <div className="rounded-xl bg-card-secondary p-4">
        <div className="mb-2 flex gap-1" dir="ltr">
          {[1, 2, 3, 4, 5].map((star) => (
            <Star
              key={star}
              size={14}
              className={
                star <= review.rating
                  ? "fill-amber-500 text-amber-500"
                  : "text-border"
              }
            />
          ))}
        </div>

        <p className="text-xs leading-7 text-foreground">
          {review.comment}
        </p>
      </div>
    </article>
  );
}
