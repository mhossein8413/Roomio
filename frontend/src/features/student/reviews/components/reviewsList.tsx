
import type { Review } from "../types/review.types";

import ReviewCard from "./reviewCard";
import ReviewsEmptyState from "./reviewsEmptyState";

type ReviewsListProps = {
  reviews: Review[];
};

export default function ReviewsList({ reviews }: ReviewsListProps) {
  if (reviews.length === 0) {
    return <ReviewsEmptyState />;
  }

  return (
    <section className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-bold text-foreground">
          بازخوردهای دریافتی
        </h2>

        <span className="text-xs text-muted-foreground">
          {reviews.length.toLocaleString("fa-IR")} نظر
        </span>
      </div>

      <div className="grid grid-cols-1 gap-4">
        {reviews.map((review) => (
          <ReviewCard key={review.id} review={review} />
        ))}
      </div>
    </section>
  );
}
