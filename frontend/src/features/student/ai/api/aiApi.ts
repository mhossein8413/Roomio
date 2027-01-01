import { apiClient } from "@/src/lib/api/client";
import { AI_ENDPOINTS } from "./constant";
import type { AIMatchingResponse } from "../types/ai.types";

export class AiMatchingError extends Error {
  status: number; code?: string; data: unknown; retryAfter?: string;
  constructor(message: string, status: number, data: unknown, code?: string, retryAfter?: string) {
    super(message); this.name = "AiMatchingError"; this.status = status; this.data = data; this.code = code; this.retryAfter = retryAfter;
  }
}
export const aiApi = {
  async getSavedRecommendations(): Promise<AIMatchingResponse> {
    try {
      const response = await apiClient.get<AIMatchingResponse>(AI_ENDPOINTS.recommendations);
      const data = response.data;
      if (!data || data.success !== true || !Array.isArray(data.rooms) || !Array.isArray(data.students) || !data.meta) {
        throw new AiMatchingError("ساختار پاسخ پیشنهادهای ذخیره‌شده معتبر نیست.", 502, data);
      }
      return data;
    } catch (error: unknown) {
      if (error instanceof AiMatchingError) throw error;
      const err = error as { message?: string; response?: { status?: number; data?: Record<string, unknown>; headers?: { [key: string]: unknown } } };
      const body = err.response?.data ?? {};
      const status = err.response?.status ?? 0;
      const message = String(body.message ?? body.detail ?? err.message ?? "دریافت پیشنهادهای ذخیره‌شده ناموفق بود.");
      throw new AiMatchingError(message, status, body, typeof body.code === "string" ? body.code : undefined);
    }
  },
  async recommendations(introduction: string): Promise<AIMatchingResponse> {
    try {
      const response = await apiClient.post<AIMatchingResponse>(AI_ENDPOINTS.recommendations, { introduction });
      const data = response.data;
      if (!data || data.success !== true || !Array.isArray(data.rooms) || !Array.isArray(data.students) || !data.meta) {
        throw new AiMatchingError("ساختار پاسخ پیشنهادهای هوشمند معتبر نیست.", 502, data);
      }
      return data;
    } catch (error: unknown) {
      if (error instanceof AiMatchingError) throw error;
      const err = error as { message?: string; response?: { status?: number; data?: Record<string, unknown>; headers?: { [key: string]: unknown } } };
      const body = err.response?.data ?? {};
      const status = err.response?.status ?? 0;
      const message = String(body.message ?? body.detail ?? extractValidationMessage(body) ?? err.message ?? "دریافت پیشنهادهای هوشمند ناموفق بود.");
      throw new AiMatchingError(message, status, body, typeof body.code === "string" ? body.code : undefined, String(err.response?.headers?.["retry-after"] ?? "") || undefined);
    }
  },
};
function extractValidationMessage(body: Record<string, unknown>): string | undefined {
  for (const value of Object.values(body)) {
    if (Array.isArray(value) && value.length && typeof value[0] === "string") return value[0];
  }
  return undefined;
}
