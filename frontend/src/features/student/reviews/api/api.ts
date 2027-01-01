import { apiClient } from "@/src/lib/api/client";
import { fetchAllPages } from "@/src/lib/shared/fetchAllPages";
import { STUDENT_REVIEWS_ENDPOINTS, STUDENT_REVIEWS_PAGE_SIZE } from "./constants";
import type { MyReviewsResponse, Review } from "../types/review.types";

export const studentReviewsApi = {
  async listMine(): Promise<Review[]> {
    const items = await fetchAllPages(async (page) => {
      const { data } = await apiClient.get<MyReviewsResponse>(
        STUDENT_REVIEWS_ENDPOINTS.mine,
        { params: { page, pageSize: STUDENT_REVIEWS_PAGE_SIZE } },
      );
      if (!data?.success || !Array.isArray(data.reviews)) {
        throw new Error("پاسخ فهرست نظرات معتبر نیست.");
      }
      return { items: data.reviews, count: data.count };
    });

    return items.map(({ author, context, ...review }) => ({
      ...review,
      author: {
        id: author.id,
        fullName: author.name,
        avatarUrl: author.avatar,
      },
      context: {
        title: context?.roomNumber ? `اتاق ${context.roomNumber}` : "هم‌دانشجو",
        description: context?.buildingName ?? "",
      },
    }));
  },
};
