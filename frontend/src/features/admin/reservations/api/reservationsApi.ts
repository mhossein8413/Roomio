import { apiClient } from "@/src/lib/api/client";
import { useAuthStore } from "@/src/features/auth/contexts/authContext";
import { RESERVATION_ENDPOINTS } from "./constants";
import type {
  CancelReservationPayload,
  ReservationDetailResponse,
  ReservationListResponse,
  ReviewReservationPayload,
} from "../types/reservation.types";

const getOrganizationId = (): number => {
  const id = useAuthStore.getState().organization?.id;
  if (id === undefined || id === null ) {
    throw new Error("اطلاعات سازمان در دسترس نیست.");
  }
  const organizationId = Number(id);
  if (!Number.isFinite(organizationId)) {
    throw new Error("شناسه سازمان معتبر نیست.");
  }
  return organizationId;
};

export const reservationsApi = {
  async list(params: {
    status: string;
    page: number;
    pageSize: number;
    search?: string;
    compatibility?: "all";
  }): Promise<ReservationListResponse> {
    const { data } = await apiClient.get<ReservationListResponse>(
      RESERVATION_ENDPOINTS.organizationReservations(getOrganizationId()),
      { params: {
        status: params.status,
        page: params.page,
        pageSize: params.pageSize,
        ...(params.search ? { search: params.search } : {}),
        compatibility: "all",
      } },
    );
    if (!data || !Array.isArray(data.reservations)) {
      throw new Error("ساختار پاسخ فهرست رزروها معتبر نیست.");
    }
    return data;
  },

  async getById(reservationId: number) {
    const { data } = await apiClient.get<ReservationDetailResponse>(
      RESERVATION_ENDPOINTS.organizationReservation(getOrganizationId(), reservationId),
    );
    if (!data?.reservation) throw new Error("جزئیات رزرو در پاسخ سرور وجود ندارد.");
    return data.reservation;
  },

  async review(reservationId: number, payload: ReviewReservationPayload) {
    if (payload.status === "rejected" && !payload.rejectionReason?.trim()) {
      throw new Error("برای رد رزرو، دلیل رد الزامی است.");
    }
    const { data } = await apiClient.post(
      RESERVATION_ENDPOINTS.reviewReservation(getOrganizationId(), reservationId),
      payload.status === "rejected"
        ? { status: payload.status, rejectionReason: payload.rejectionReason?.trim() }
        : { status: payload.status },
    );
    return data;
  },

  async cancel(reservationId: number, payload: CancelReservationPayload) {
    if (!payload.cancellationReason.trim()) {
      throw new Error("دلیل لغو رزرو الزامی است.");
    }
    const { data } = await apiClient.post(
      RESERVATION_ENDPOINTS.cancelReservation(getOrganizationId(), reservationId),
      { cancellationReason: payload.cancellationReason.trim() },
    );
    return data;
  },
};
