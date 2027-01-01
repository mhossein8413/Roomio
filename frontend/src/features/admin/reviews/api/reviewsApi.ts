import { apiClient } from "@/src/lib/api/client";
import { useAuthStore } from "@/src/features/auth/contexts/authContext";
import { REVIEWS_ENDPOINTS } from "./constant";
import type {
  ReviewListResponse,
  ReviewModerationPayload,
} from "../types/review.types";

function organizationId(): number {
  const raw = useAuthStore.getState().organization?.id;
  const id = Number(raw);
  if (!raw || !Number.isInteger(id) || id <= 0)
    throw new Error("شناسه مجموعه در اطلاعات کاربر معتبر نیست.");
  return id;
}

export const reviewsApi = {
  async list(params: {
    type: "all" | "room" | "person";
    status: "all" | "pending" | "published" | "hidden";
    rating: string;
    search: string;
    page: number;
    pageSize: number;
    sortBy: "newest" | "oldest" | "highest" | "lowest";
  }): Promise<ReviewListResponse> {
    const { data } = await apiClient.get<ReviewListResponse>(
      REVIEWS_ENDPOINTS.organizationReviews(organizationId()),
      {
        params: {
          type: params.type,
          status: params.status,
          ...(params.rating !== "all" ? { rating: Number(params.rating) } : {}),
          ...(params.search.trim() ? { search: params.search.trim() } : {}),
          page: params.page,
          pageSize: params.pageSize,
          sortBy: params.sortBy,
        },
      },
    );
    if (!data || !Array.isArray(data.reviews) || !data.stats)
      throw new Error("ساختار پاسخ فهرست نظرات معتبر نیست.");
    return data;
  },

  async moderate(
    reviewType: "room" | "person",
    reviewId: number,
    payload: ReviewModerationPayload,
  ) {
    const { data } = await apiClient.patch(
      REVIEWS_ENDPOINTS.moderateReview(organizationId(), reviewType, reviewId),
      {
        status: payload.status,
        ...(payload.moderationNote?.trim()
          ? { moderationNote: payload.moderationNote.trim() }
          : {}),
      },
    );
    return data;
  },
};
