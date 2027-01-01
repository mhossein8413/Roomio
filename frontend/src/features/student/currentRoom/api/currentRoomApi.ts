import { CURRENTROOM_ENDPOINTS } from "./constants";
import { apiClient } from "@/src/lib/api/client";

import type {
  CreateRoomReviewPayload,
  CreateStudentReviewPayload,
  CurrentRoomResponse,
  ReviewCreateResponse,
} from "../types/types";

function extractErrorMessage(err: unknown, fallback: string): string {
  if (!err || typeof err !== "object") return fallback;

  const anyErr = err as {
    response?: { data?: unknown; status?: number };
    message?: string;
  };

  const data = anyErr.response?.data;
  if (data && typeof data === "object") {
    const payload = data as Record<string, unknown>;

    if (typeof payload.message === "string" && payload.message.trim()) {
      return payload.message;
    }
    if (typeof payload.detail === "string" && payload.detail.trim()) {
      return payload.detail;
    }

    const fieldMessages: string[] = [];
    for (const [key, value] of Object.entries(payload)) {
      if (key === "success" || key === "code") continue;
      if (Array.isArray(value) && value.length > 0) {
        fieldMessages.push(String(value[0]));
      } else if (typeof value === "string" && value.trim()) {
        fieldMessages.push(value);
      }
    }
    if (fieldMessages.length > 0) return fieldMessages.join(" ");
  }

  if (typeof anyErr.message === "string" && anyErr.message.trim()) {
    return anyErr.message;
  }

  return fallback;
}

export const currentRoomApi = {
  async currentRoom(): Promise<CurrentRoomResponse> {
    try {
      const { data } = await apiClient.get<CurrentRoomResponse>(
        CURRENTROOM_ENDPOINTS.currentRoom,
      );

      if (!data || !data.currentRoom || !data.myBed) {
        throw new Error("ساختار پاسخ اتاق فعلی معتبر نیست.");
      }

      return data;
    } catch (err) {
      throw new Error(
        extractErrorMessage(err, "دریافت اطلاعات اتاق فعلی ناموفق بود."),
      );
    }
  },

  async createRoomReview(
    payload: CreateRoomReviewPayload,
  ): Promise<ReviewCreateResponse> {
    try {
      const { data } = await apiClient.post<ReviewCreateResponse>(
        CURRENTROOM_ENDPOINTS.roomReview,
        {
          rating: payload.rating,
          comment: payload.comment.trim(),
        },
      );

      if (!data?.success) {
        throw new Error(data?.message || "ثبت نظر اتاق با موفقیت انجام نشد.");
      }

      return data;
    } catch (err) {
      throw new Error(
        extractErrorMessage(
          err,
          "ثبت نظر اتاق ناموفق بود. لطفاً دوباره تلاش کنید.",
        ),
      );
    }
  },

  async createStudentReview(
    payload: CreateStudentReviewPayload,
  ): Promise<ReviewCreateResponse> {
    try {
      const { data } = await apiClient.post<ReviewCreateResponse>(
        CURRENTROOM_ENDPOINTS.studentReview,
        {
          targetStudentId: payload.targetStudentId,
          rating: payload.rating,
          comment: payload.comment.trim(),
        },
      );

      if (!data?.success) {
        throw new Error(
          data?.message || "ثبت نظر هم‌اتاقی با موفقیت انجام نشد.",
        );
      }

      return data;
    } catch (err) {
      throw new Error(
        extractErrorMessage(
          err,
          "ثبت نظر هم‌اتاقی ناموفق بود. لطفاً دوباره تلاش کنید.",
        ),
      );
    }
  },
};
