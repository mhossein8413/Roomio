
"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { reviewsApi } from "../api/reviewsApi";
import { REVIEWS_PAGE_SIZE } from "../api/constant";
import type {
  Review,
  ReviewModerationPayload,
  ReviewSortOption,
  ReviewStatus,
  ReviewStatusFilter,
  ReviewTypeFilter,
  ReviewStatsData,
} from "../types/review.types";

const emptyStats: ReviewStatsData = {
  total: 0,
  average: 0,
  published: 0,
  pending: 0,
  hidden: 0,
};

export default function useReviews() {
  const [reviews, setReviews] = useState<Review[]>([]);
  const [stats, setStats] = useState<ReviewStatsData>(emptyStats);

  const [search, setSearchState] = useState("");
  const [statusFilter, setStatusFilterState] =
    useState<ReviewStatusFilter>("all");
  const [ratingFilter, setRatingFilterState] = useState("all");
  const [typeFilter, setTypeFilterState] =
    useState<ReviewTypeFilter>("all");
  const [sortBy, setSortByState] =
    useState<ReviewSortOption>("newest");

  const [selectedReview, setSelectedReview] =
    useState<Review | null>(null);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState("");

  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalCount, setTotalCount] = useState(0);
  const [nextPage, setNextPage] = useState<number | null>(null);
  const [previousPage, setPreviousPage] = useState<number | null>(null);

  const requestId = useRef(0);
  const mountedRef = useRef(false);

  // دریافت نظرات
  const loadReviews = useCallback(
    async (showLoading = true) => {
      const currentRequest = ++requestId.current;

      if (showLoading) {
        setLoading(true);
      }

      try {
        const response = await reviewsApi.list({
          type: typeFilter,
          status: statusFilter,
          rating: ratingFilter,
          search,
          page,
          pageSize: REVIEWS_PAGE_SIZE,
          sortBy,
        });

        if (
          !mountedRef.current ||
          currentRequest !== requestId.current
        ) {
          return;
        }

        const normalized: Review[] = response.reviews.map((item) => ({
          id: item.id,
          type: item.type,
          studentName: item.studentName ?? "نامشخص",
          studentNumber: item.studentNumber ?? "—",
          avatar: item.avatar ?? null,
          rating: Math.min(
            5,
            Math.max(1, item.rating),
          ) as Review["rating"],
          comment: item.comment ?? "",
          createdAt: item.createdAt ?? "",
          status: item.status,
          roomNumber: item.roomNumber ?? "—",
          buildingName: item.buildingName ?? "—",
          targetStudentName: item.targetStudentName ?? "—",
          targetStudentNumber: item.targetStudentNumber ?? "—",
          moderationNote: item.moderationNote ?? null,
        }));

        setReviews(normalized);
        setStats(response.stats);
        setTotalCount(response.count);
        setTotalPages(Math.max(1, response.totalPages || 1));
        setNextPage(response.nextPage ?? null);
        setPreviousPage(response.previousPage ?? null);

        setError(null);

        setSelectedReview((current) =>
          current
            ? normalized.find(
                (item) =>
                  item.id === current.id &&
                  item.type === current.type,
              ) ?? null
            : null,
        );
      } catch (e) {
        if (
          mountedRef.current &&
          currentRequest === requestId.current
        ) {
          setError(
            e instanceof Error
              ? e.message
              : "دریافت نظرات ناموفق بود.",
          );
        }
      } finally {
        if (
          mountedRef.current &&
          currentRequest === requestId.current
        ) {
          setLoading(false);
        }
      }
    },
    [
      typeFilter,
      statusFilter,
      ratingFilter,
      search,
      page,
      sortBy,
    ],
  );

  // مدیریت وضعیت Mount و Unmount
  useEffect(() => {
    mountedRef.current = true;

    return () => {
      mountedRef.current = false;
      requestId.current += 1;
    };
  }, []);

  // بارگذاری نظرات هنگام تغییر فیلترها
  useEffect(() => {
    const currentRequest = ++requestId.current;

    reviewsApi
      .list({
        type: typeFilter,
        status: statusFilter,
        rating: ratingFilter,
        search,
        page,
        pageSize: REVIEWS_PAGE_SIZE,
        sortBy,
      })
      .then((response) => {
        if (
          !mountedRef.current ||
          currentRequest !== requestId.current
        ) {
          return;
        }

        const normalized: Review[] = response.reviews.map((item) => ({
          id: item.id,
          type: item.type,
          studentName: item.studentName ?? "نامشخص",
          studentNumber: item.studentNumber ?? "—",
          avatar: item.avatar ?? null,
          rating: Math.min(
            5,
            Math.max(1, item.rating),
          ) as Review["rating"],
          comment: item.comment ?? "",
          createdAt: item.createdAt ?? "",
          status: item.status,
          roomNumber: item.roomNumber ?? "—",
          buildingName: item.buildingName ?? "—",
          targetStudentName: item.targetStudentName ?? "—",
          targetStudentNumber: item.targetStudentNumber ?? "—",
          moderationNote: item.moderationNote ?? null,
        }));

        setReviews(normalized);
        setStats(response.stats);
        setTotalCount(response.count);
        setTotalPages(Math.max(1, response.totalPages || 1));
        setNextPage(response.nextPage ?? null);
        setPreviousPage(response.previousPage ?? null);
        setError(null);

        setSelectedReview((current) =>
          current
            ? normalized.find(
                (item) =>
                  item.id === current.id &&
                  item.type === current.type,
              ) ?? null
            : null,
        );
      })
      .catch((e: unknown) => {
        if (
          mountedRef.current &&
          currentRequest === requestId.current
        ) {
          setError(
            e instanceof Error
              ? e.message
              : "دریافت نظرات ناموفق بود.",
          );
        }
      })
      .finally(() => {
        if (
          mountedRef.current &&
          currentRequest === requestId.current
        ) {
          setLoading(false);
        }
      });

    return () => {
      // بی‌اعتبار کردن درخواست قبلی
      if (currentRequest === requestId.current) {
        requestId.current += 1;
      }
    };
  }, [
    typeFilter,
    statusFilter,
    ratingFilter,
    search,
    page,
    sortBy,
  ]);

  // تغییر فیلتر و بازگشت به صفحه اول
  const changeAndReset = <T,>(
    setter: (value: T) => void,
    value: T,
  ) => {
    setter(value);
    setPage(1);
  };

  // تغییر وضعیت نظر
  const updateReviewStatus = async (
    id: number,
    type: "room" | "person",
    status: ReviewStatus,
    moderationNote?: string,
  ): Promise<boolean> => {
    setSaving(true);
    setError(null);

    try {
      const payload: ReviewModerationPayload = {
        status,
        ...(moderationNote?.trim()
          ? { moderationNote: moderationNote.trim() }
          : {}),
      };

      await reviewsApi.moderate(type, id, payload);

      setNotice("وضعیت نظر با موفقیت به‌روزرسانی شد.");

      await loadReviews(false);

      return true;
    } catch (e) {
      const message =
        e instanceof Error
          ? e.message
          : "تغییر وضعیت نظر ناموفق بود.";

      setError(message);
      setNotice(message);

      return false;
    } finally {
      setSaving(false);
    }
  };

  return {
    reviews,
    filteredReviews: reviews,
    stats,

    search,
    setSearch: (v: string) =>
      changeAndReset(setSearchState, v),

    statusFilter,
    setStatusFilter: (v: ReviewStatusFilter) =>
      changeAndReset(setStatusFilterState, v),

    ratingFilter,
    setRatingFilter: (v: string) =>
      changeAndReset(setRatingFilterState, v),

    typeFilter,
    setTypeFilter: (v: ReviewTypeFilter) =>
      changeAndReset(setTypeFilterState, v),

    sortBy,
    setSortBy: (v: ReviewSortOption) =>
      changeAndReset(setSortByState, v),

    selectedReview,
    setSelectedReview,

    updateReviewStatus,

    loading,
    saving,
    error,
    notice,
    setNotice,

    page,
    pageSize: REVIEWS_PAGE_SIZE,
    totalPages,
    totalCount,
    nextPage,
    previousPage,

    goToPage: (v: number) =>
      setPage(Math.min(Math.max(1, v), totalPages)),

    refresh: () => loadReviews(true),
  };
}
