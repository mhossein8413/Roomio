
"use client";

import ReviewsHeader from "./reviewsHeader";
import ReviewsStats from "./reviewsStats";
import ReviewsFilters from "./reviewsFilters";
import ReviewsList from "./reviewsList";

import { useReviews } from "../hooks/useReviews";

export default function ReviewsPage() {
  const {
    reviews,
    stats,
    filters,
    loading,
    error,
    reload,
    updateRating,
    updateSort,
    resetFilters,
  } = useReviews();

  return (
    <main className="mx-auto w-full max-w-[1370px] space-y-5 px-4 py-6 sm:px-6">
      <ReviewsHeader />

      {loading ? (
        <p className="rounded-2xl border border-border bg-card p-10 text-center text-sm text-muted-foreground">
          در حال دریافت نظرات...
        </p>
      ) : error ? (
        <div role="alert" className="rounded-2xl border border-border bg-card p-10 text-center">
          <p className="text-sm text-rose-600">{error}</p>
          <button type="button" onClick={reload} className="mt-4 rounded-xl bg-primary px-5 py-3 text-sm font-semibold text-white">
            تلاش دوباره
          </button>
        </div>
      ) : (
        <>
      <ReviewsStats stats={stats} />

      <ReviewsFilters
        filters={filters}
        onRatingChange={updateRating}
        onSortChange={updateSort}
        onReset={resetFilters}
      />

      <ReviewsList reviews={reviews} />
        </>
      )}
    </main>
  );
}
