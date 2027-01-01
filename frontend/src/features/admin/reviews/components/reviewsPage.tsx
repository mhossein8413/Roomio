"use client";
import type { PersonReview, RoomReview } from "../types/review.types";
import { useState } from "react";
import { MessageSquare, RefreshCw, X, AlertCircle,LoaderCircle } from "lucide-react";
import useReviews from "../hooks/useReviews";
import ReviewStats from "./reviewStats";
import ReviewFilters from "./reviewFilters";
import ReviewCard from "./reviewCard";
import PersonReviewCard from "./personReviewCard";
import ReviewDetailsDialog from "./reviewDetailsDialog";

export default function ReviewsPage() {
  const {
    filteredReviews,
    stats,
    search,
    setSearch,
    statusFilter,
    setStatusFilter,
    ratingFilter,
    setRatingFilter,
    typeFilter,
    setTypeFilter,
    sortBy,
    setSortBy,
    selectedReview,
    setSelectedReview,
    updateReviewStatus,
    loading,
    saving,
    error,
    notice,
    setNotice,
    page,
    totalPages,
    totalCount,
    goToPage,
    refresh,
  } = useReviews();
  const [showNotice, setShowNotice] = useState(true);
  return (
    <div className="mx-auto w-full max-w-[1600px] space-y-6">
      <header>
        <span className="text-xs font-medium text-primary">
          مدیریت بازخوردها
        </span>
        <h1 className="mt-2 text-2xl font-bold text-foreground">
          نظرات و امتیازها
        </h1>
        <p className="mt-2 text-sm text-muted-foreground">
          نظرات دانشجویان و امتیازهای ثبت‌شده برای اتاق‌ها را مدیریت کنید.
        </p>
      </header>
      <ReviewStats stats={stats} />
      {error && (
        <div
          role="alert"
          className="flex items-center justify-between gap-3 rounded-xl border border-red-500/20 bg-red-500/5 p-3 text-sm text-red-600"
        >
          <span>{error}</span>
          <button
            type="button"
            onClick={() => void refresh()}
            className="underline"
          >
            تلاش مجدد
          </button>
        </div>
      )}
      <section className="overflow-hidden rounded-2xl border border-border bg-card">
        <div className="flex flex-wrap items-center justify-between gap-3 p-4">
          <div>
            <h2 className="font-semibold text-foreground">فهرست نظرات</h2>
            <p className="mt-1 text-xs text-muted-foreground">
              {totalCount.toLocaleString("fa-IR")} نظر
            </p>
          </div>
          <button
            type="button"
            disabled={loading}
            onClick={() => void refresh()}
            className="flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-xs text-foreground disabled:opacity-50"
          >
            <RefreshCw size={14} />
            بروزرسانی
          </button>
        </div>
        <ReviewFilters
          search={search}
          statusFilter={statusFilter}
          ratingFilter={ratingFilter}
          typeFilter={typeFilter}
          sortBy={sortBy}
          onSearchChange={setSearch}
          onStatusChange={setStatusFilter}
          onRatingChange={setRatingFilter}
          onTypeChange={setTypeFilter}
          onSortChange={setSortBy}
        />
        <div className="border-t border-border p-4">
          {loading ? (
<div className="flex min-h-64 flex-col items-center justify-center gap-4 p-12">
        <LoaderCircle
          size={36}
          className="animate-spin text-primary"
        />

        <p className="text-sm font-medium text-foreground">
          در حال دریافت درخواست‌ها...
        </p>

        <p className="text-xs text-muted-foreground">
          لطفاً تا دریافت اطلاعات منتظر بمانید.
        </p>
      </div>
          ) : filteredReviews.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <MessageSquare size={36} className="text-muted-foreground" />
              <p className="mt-4 text-sm text-muted-foreground">
                نظری با این مشخصات پیدا نشد.
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
              {filteredReviews.map((review) =>
                review.type === "person" ? (
                  <PersonReviewCard
                    key={`person-${review.id}`}
                    review={review as PersonReview}
                    onView={setSelectedReview}
                  />
                ) : (
                  <ReviewCard
                    key={`room-${review.id}`}
                    review={review as RoomReview}
                    onView={setSelectedReview}
                  />
                ),
              )}
            </div>
          )}
        </div>
        <div className="flex items-center justify-between border-t border-border p-4">
          <span className="text-xs text-muted-foreground">
            صفحه {page.toLocaleString("fa-IR")} از{" "}
            {totalPages.toLocaleString("fa-IR")}
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={loading || page <= 1}
              onClick={() => goToPage(page - 1)}
              className="rounded-lg border border-border px-3 py-2 text-xs disabled:opacity-40"
            >
              قبلی
            </button>
            <button
              type="button"
              disabled={loading || page >= totalPages}
              onClick={() => goToPage(page + 1)}
              className="rounded-lg border border-border px-3 py-2 text-xs disabled:opacity-40"
            >
              بعدی
            </button>
          </div>
        </div>
      </section>
      {selectedReview && (
        <ReviewDetailsDialog
          review={selectedReview}
          onClose={() => setSelectedReview(null)}
          onStatusChange={updateReviewStatus}
          saving={saving}
        />
      )}
      {notice && showNotice && (
        <div
          role="status"
          className="fixed bottom-5 left-5 z-120 flex max-w-[calc(100%-40px)] items-center gap-3 rounded-xl border border-border bg-card px-4 py-3 text-sm text-foreground shadow-xl"
        >
          <AlertCircle size={18} />
          <span>{notice}</span>
          <button
            type="button"
            onClick={() => {
              setShowNotice(false);
              setNotice("");
            }}
            aria-label="بستن"
          >
            <X size={15} />
          </button>
        </div>
      )}
    </div>
  );
}
