"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

import { studentReviewsApi } from "../api/api";
import { errorMessage } from "@/src/lib/shared/fetchAllPages";
import {
  calculateReviewStats,
  filterReviews,
} from "../utils/review.utils";

import type { Review, ReviewFilters } from "../types/review.types";

export function useReviews() {
  const [filters, setFilters] = useState<ReviewFilters>({
    rating: "all",
    sort: "newest",
  });
  const [allReviews, setAllReviews] = useState<Review[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;

    const load = async () => {
      try {
        const result = await studentReviewsApi.listMine();
        if (!active) return;
        setAllReviews(result);
        setError("");
      } catch (e) {
        if (active) setError(errorMessage(e, "دریافت نظرات ناموفق بود."));
      } finally {
        if (active) setLoading(false);
      }
    };

    void load();

    return () => {
      active = false;
    };
  }, [reloadKey]);

  const reload = useCallback(() => {
    setLoading(true);
    setError("");
    setReloadKey((key) => key + 1);
  }, []);

  const stats = useMemo(
    () => calculateReviewStats(allReviews),
    [allReviews],
  );

  const filteredReviews = useMemo(
    () => filterReviews(allReviews, filters),
    [allReviews, filters],
  );

  const updateRating = (rating: ReviewFilters["rating"]) => {
    setFilters((current) => ({
      ...current,
      rating,
    }));
  };

  const updateSort = (sort: ReviewFilters["sort"]) => {
    setFilters((current) => ({
      ...current,
      sort,
    }));
  };

  const resetFilters = () => {
    setFilters({
      rating: "all",
      sort: "newest",
    });
  };

  return {
    reviews: filteredReviews,
    stats,
    filters,
    loading,
    error,
    reload,
    updateRating,
    updateSort,
    resetFilters,
  };
}
