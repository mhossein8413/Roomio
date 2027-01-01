
import type {
  Review,
  ReviewFilters,
  ReviewStats,
} from "../types/review.types";

export function calculateReviewStats(
  reviews: Review[],
): ReviewStats {
  const distribution: ReviewStats["ratingDistribution"] = {
    1: 0,
    2: 0,
    3: 0,
    4: 0,
    5: 0,
  };

  reviews.forEach((review) => {
    const rating = Math.min(5, Math.max(1, Math.round(review.rating))) as
      1 | 2 | 3 | 4 | 5;

    distribution[rating]++;
  });

  const totalReviews = reviews.length;

  const averageRating =
    totalReviews === 0
      ? 0
      : reviews.reduce((sum, review) => sum + review.rating, 0) /
        totalReviews;

  return {
    averageRating: Number(averageRating.toFixed(1)),
    totalReviews,
    ratingDistribution: distribution,
  };
}

export function filterReviews(
  reviews: Review[],
  filters: ReviewFilters,
): Review[] {
  let result = [...reviews];

  if (filters.rating !== "all") {
    result = result.filter(
      (review) => Math.round(review.rating) === Number(filters.rating),
    );
  }

  switch (filters.sort) {
    case "newest":
      result.sort(
        (a, b) =>
          new Date(b.createdAt).getTime() -
          new Date(a.createdAt).getTime(),
      );
      break;

    case "oldest":
      result.sort(
        (a, b) =>
          new Date(a.createdAt).getTime() -
          new Date(b.createdAt).getTime(),
      );
      break;

    case "highest":
      result.sort((a, b) => b.rating - a.rating);
      break;

    case "lowest":
      result.sort((a, b) => a.rating - b.rating);
      break;
  }

  return result;
}

export function formatReviewDate(date: string): string {
  return new Intl.DateTimeFormat("fa-IR", {
    year: "numeric",
    month: "long",
    day: "numeric",
  }).format(new Date(date));
}
