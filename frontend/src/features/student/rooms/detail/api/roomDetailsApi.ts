import { ROOMDETAIL_ENDPOINTS } from "./constant";
import { apiClient } from "@/src/lib/api/client";

import type {
  RoomDetailResponse,
  BedReservationPayload,
  BedReservationResponse,
  CancelReservationResponse,
  RelocationRequestPayload,
  RelocationRequestResponse,
  RelocationRequestsResponse,
  RelocationRespondPayload,
  RelocationRespondResponse,
  RelocationCancelResponse,
} from "../types/types";

export const detailApi = {
  async details(roomId: number): Promise<RoomDetailResponse> {
    const { data } = await apiClient.get<RoomDetailResponse>(
      ROOMDETAIL_ENDPOINTS.roomDetails(roomId),
    );

    if (!data || !data.room || !Array.isArray(data.beds)) {
      throw new Error("ساختار پاسخ جزئیات اتاق معتبر نیست.");
    }

    return data;
  },

  async reserveBed(
    payload: BedReservationPayload,
  ): Promise<BedReservationResponse> {
    const body: Record<string, unknown> = {
      bedId: payload.bedId,
    };

    if (payload.startDate) body.startDate = payload.startDate;
    if (payload.endDate !== undefined) body.endDate = payload.endDate;

    const { data } = await apiClient.post<BedReservationResponse>(
      ROOMDETAIL_ENDPOINTS.reserveBed,
      body,
    );

    if (!data || !data.reservation) {
      throw new Error("ساختار پاسخ ثبت رزرو تخت معتبر نیست.");
    }

    return data;
  },

  async cancelReservation(
    reservationId: number,
  ): Promise<CancelReservationResponse> {
    const { data } = await apiClient.post<CancelReservationResponse>(
      ROOMDETAIL_ENDPOINTS.cancelReservation(reservationId),
    );

    if (!data || !data.reservation) {
      throw new Error("ساختار پاسخ لغو رزرو معتبر نیست.");
    }

    return data;
  },

  async relocationRequests(params?: {
    direction?: "ALL" | "SENT" | "RECEIVED";
    status?: string;
    page?: number;
    pageSize?: number;
  }): Promise<RelocationRequestsResponse> {
    const { data } = await apiClient.get<RelocationRequestsResponse>(
      ROOMDETAIL_ENDPOINTS.relocationRequests,
      {
        params: {
          ...(params?.direction ? { direction: params.direction } : {}),
          ...(params?.status ? { status: params.status } : {}),
          ...(params?.page ? { page: params.page } : {}),
          ...(params?.pageSize ? { pageSize: params.pageSize } : {}),
        },
      },
    );

    if (!data || !Array.isArray(data.requests)) {
      throw new Error("ساختار پاسخ درخواست‌های جابه‌جایی معتبر نیست.");
    }

    return data;
  },

  async createRelocationRequest(
    payload: RelocationRequestPayload,
  ): Promise<RelocationRequestResponse> {
    const body: Record<string, unknown> = {
      roomId: payload.roomId,
      requestedBedId: payload.requestedBedId,
      reason: payload.reason,
    };

    if (payload.requestedMoveDate) {
      body.requestedMoveDate = payload.requestedMoveDate;
    }

    const { data } = await apiClient.post<RelocationRequestResponse>(
      ROOMDETAIL_ENDPOINTS.relocationRequests,
      body,
    );

    if (!data || !data.request) {
      throw new Error("ساختار پاسخ ثبت درخواست جابه‌جایی معتبر نیست.");
    }

    return data;
  },

  async respondRelocationRequest(
    requestId: number,
    payload: RelocationRespondPayload,
  ): Promise<RelocationRespondResponse> {
    const body: Record<string, unknown> = {
      response: payload.response,
    };

    if (payload.note?.trim()) body.note = payload.note.trim();

    const { data } = await apiClient.post<RelocationRespondResponse>(
      ROOMDETAIL_ENDPOINTS.respondRelocation(requestId),
      body,
    );

    if (!data || !data.request) {
      throw new Error("ساختار پاسخ پاسخ به درخواست جابه‌جایی معتبر نیست.");
    }

    return data;
  },

  async cancelRelocationRequest(
    requestId: number,
  ): Promise<RelocationCancelResponse> {
    const { data } = await apiClient.post<RelocationCancelResponse>(
      ROOMDETAIL_ENDPOINTS.cancelRelocation(requestId),
    );

    if (!data || !data.request) {
      throw new Error("ساختار پاسخ لغو درخواست جابه‌جایی معتبر نیست.");
    }

    return data;
  },
};