import axios from "axios";
import { apiClient } from "@/src/lib/api/client";

import type {
  ChatMessage,
  ChatMessagesResponse,
  ChatRoomInfoResponse,
  SendMessagePayload,
} from "../types/chat.types";

// apiClient این مسیرها را از طریق /api/backend به بک‌اند می‌فرستد.
const CHAT_ENDPOINTS = {
  room: "/api/me/room/chat/",
  messages: "/api/me/room/chat/messages/",
} as const;

export const chatApi = {
  getRoomInfo: async (): Promise<ChatRoomInfoResponse> => {
    const { data } = await apiClient.get<ChatRoomInfoResponse>(CHAT_ENDPOINTS.room);
    return data;
  },

  getMessages: async (
    cursor?: string | null,
    limit = 30,
  ): Promise<ChatMessagesResponse> => {
    const { data } = await apiClient.get<ChatMessagesResponse>(
      CHAT_ENDPOINTS.messages,
      { params: { limit, ...(cursor ? { cursor } : {}) } },
    );
    return data;
  },

  // پاسخ این سرویس مستقیماً خود پیام است (بدون envelope).
  sendMessage: async (payload: SendMessagePayload): Promise<ChatMessage> => {
    const { data } = await apiClient.post<ChatMessage>(
      CHAT_ENDPOINTS.messages,
      payload,
    );
    return data;
  },

  // توکن در کوکی httpOnly است؛ آدرس سوکت را Route Handler می‌سازد.
  getSocketUrl: async (): Promise<string> => {
    const { data } = await axios.get<{ url: string }>("/api/chat/socket", {
      timeout: 15000,
    });
    return data.url;
  },
};

export function getChatErrorStatus(error: unknown): number {
  return axios.isAxiosError(error) ? (error.response?.status ?? 0) : 0;
}

export function getChatErrorMessage(error: unknown): string {
  const status = getChatErrorStatus(error);

  // پیام خطاهای 4xx را interceptor پروژه از پاسخ بک‌اند برمی‌دارد.
  if (status >= 400 && status < 500 && error instanceof Error) {
    return error.message;
  }

  return "خطا در ارتباط با سرور. دوباره تلاش کنید.";
}
