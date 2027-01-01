"use client";

import { useCallback, useEffect, useState } from "react";
import { detailApi } from "../api/roomDetailsApi";

import type {
  RoomDetail,
  RoomBed,
  Roommate,
  RoomReview,
  RoomReviewStats,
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

export type RelocationRequestsParams = {
  direction?: "ALL" | "SENT" | "RECEIVED";
  status?: string;
  page?: number;
  pageSize?: number;
};

type UseRoomDetailsReturn = {
  room: RoomDetail | null;
  beds: RoomBed[];
  roommates: Roommate[];
  reviews: RoomReview[];
  reviewStats: RoomReviewStats | null;
  response: RoomDetailResponse | null;

  loading: boolean;
  error: string | null;

  reservationLoading: boolean;
  reservationError: string | null;
  reservationResponse: BedReservationResponse | null;
  cancelReservationResponse: CancelReservationResponse | null;
  reserveBed: (payload: BedReservationPayload) => Promise<BedReservationResponse>;
  cancelReservation: (reservationId: number) => Promise<CancelReservationResponse>;

  relocationRequests: RelocationRequestsResponse | null;
  relocationLoading: boolean;
  relocationError: string | null;
  relocationActionLoading: boolean;
  relocationActionError: string | null;
  relocationRequestResponse: RelocationRequestResponse | null;
  relocationRespondResponse: RelocationRespondResponse | null;
  relocationCancelResponse: RelocationCancelResponse | null;

  loadRelocationRequests: (params?: RelocationRequestsParams) => Promise<void>;
  createRelocationRequest: (payload: RelocationRequestPayload) => Promise<RelocationRequestResponse>;
  respondRelocationRequest: (
    requestId: number,
    payload: RelocationRespondPayload,
  ) => Promise<RelocationRespondResponse>;
  cancelRelocationRequest: (requestId: number) => Promise<RelocationCancelResponse>;

  refresh: () => Promise<void>;
};

export function useRoomDetails(roomId: number | null): UseRoomDetailsReturn {
  const [response, setResponse] = useState<RoomDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [reservationLoading, setReservationLoading] = useState(false);
  const [reservationError, setReservationError] = useState<string | null>(null);
  const [reservationResponse, setReservationResponse] =
    useState<BedReservationResponse | null>(null);
  const [cancelReservationResponse, setCancelReservationResponse] =
    useState<CancelReservationResponse | null>(null);

  const [relocationRequests, setRelocationRequests] =
    useState<RelocationRequestsResponse | null>(null);
  const [relocationLoading, setRelocationLoading] = useState(false);
  const [relocationError, setRelocationError] = useState<string | null>(null);
  const [relocationActionLoading, setRelocationActionLoading] = useState(false);
  const [relocationActionError, setRelocationActionError] =
    useState<string | null>(null);
  const [relocationRequestResponse, setRelocationRequestResponse] =
    useState<RelocationRequestResponse | null>(null);
  const [relocationRespondResponse, setRelocationRespondResponse] =
    useState<RelocationRespondResponse | null>(null);
  const [relocationCancelResponse, setRelocationCancelResponse] =
    useState<RelocationCancelResponse | null>(null);

  const loadRoomDetails = useCallback(async () => {
    if (roomId === null || roomId <= 0) {
      setResponse(null);
      setError("شناسه اتاق معتبر نیست.");
      setLoading(false);
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const result = await detailApi.details(roomId);
      setResponse(result);
    } catch (err) {
      setResponse(null);
      setError(
        err instanceof Error
          ? err.message
          : "دریافت اطلاعات جزئیات اتاق ناموفق بود.",
      );
    } finally {
      setLoading(false);
    }
  }, [roomId]);

  const loadRelocationRequests = useCallback(
    async (params?: RelocationRequestsParams) => {
      setRelocationLoading(true);
      setRelocationError(null);
      try {
        const result = await detailApi.relocationRequests({
          direction: "ALL",
          status: "ALL",
          page: 1,
          pageSize: 100,
          ...params,
        });
        setRelocationRequests(result);
      } catch (err) {
        setRelocationError(
          err instanceof Error
            ? err.message
            : "دریافت درخواست‌های جابه‌جایی ناموفق بود.",
        );
      } finally {
        setRelocationLoading(false);
      }
    },
    [],
  );

  const reserveBed = useCallback(
    async (payload: BedReservationPayload) => {
      setReservationLoading(true);
      setReservationError(null);
      setReservationResponse(null);
      try {
        const result = await detailApi.reserveBed(payload);
        setReservationResponse(result);
        await loadRoomDetails();
        return result;
      } catch (err) {
        setReservationError(
          err instanceof Error ? err.message : "ثبت درخواست رزرو تخت ناموفق بود.",
        );
        throw err;
      } finally {
        setReservationLoading(false);
      }
    },
    [loadRoomDetails],
  );

  const cancelReservation = useCallback(
    async (reservationId: number) => {
      setReservationLoading(true);
      setReservationError(null);
      setCancelReservationResponse(null);
      try {
        const result = await detailApi.cancelReservation(reservationId);
        setCancelReservationResponse(result);
        await loadRoomDetails();
        return result;
      } catch (err) {
        setReservationError(
          err instanceof Error ? err.message : "لغو درخواست رزرو ناموفق بود.",
        );
        throw err;
      } finally {
        setReservationLoading(false);
      }
    },
    [loadRoomDetails],
  );

  const createRelocationRequest = useCallback(
    async (payload: RelocationRequestPayload) => {
      setRelocationActionLoading(true);
      setRelocationActionError(null);
      setRelocationRequestResponse(null);
      try {
        const result = await detailApi.createRelocationRequest(payload);
        setRelocationRequestResponse(result);
        await Promise.all([loadRelocationRequests(), loadRoomDetails()]);
        return result;
      } catch (err) {
        setRelocationActionError(
          err instanceof Error
            ? err.message
            : "ثبت درخواست جابه‌جایی ناموفق بود.",
        );
        throw err;
      } finally {
        setRelocationActionLoading(false);
      }
    },
    [loadRelocationRequests, loadRoomDetails],
  );

  const respondRelocationRequest = useCallback(
    async (requestId: number, payload: RelocationRespondPayload) => {
      setRelocationActionLoading(true);
      setRelocationActionError(null);
      setRelocationRespondResponse(null);
      try {
        const result = await detailApi.respondRelocationRequest(requestId, payload);
        setRelocationRespondResponse(result);
        await loadRelocationRequests();
        return result;
      } catch (err) {
        setRelocationActionError(
          err instanceof Error
            ? err.message
            : "ثبت پاسخ درخواست جابه‌جایی ناموفق بود.",
        );
        throw err;
      } finally {
        setRelocationActionLoading(false);
      }
    },
    [loadRelocationRequests],
  );

  const cancelRelocationRequest = useCallback(
    async (requestId: number) => {
      setRelocationActionLoading(true);
      setRelocationActionError(null);
      setRelocationCancelResponse(null);
      try {
        const result = await detailApi.cancelRelocationRequest(requestId);
        setRelocationCancelResponse(result);
        await Promise.all([loadRelocationRequests(), loadRoomDetails()]);
        return result;
      } catch (err) {
        setRelocationActionError(
          err instanceof Error
            ? err.message
            : "لغو درخواست جابه‌جایی ناموفق بود.",
        );
        throw err;
      } finally {
        setRelocationActionLoading(false);
      }
    },
    [loadRelocationRequests, loadRoomDetails],
  );

  const refresh = useCallback(async () => {
    await Promise.all([loadRoomDetails(), loadRelocationRequests()]);
  }, [loadRoomDetails, loadRelocationRequests]);

  // دریافت اولیه جزئیات اتاق و درخواست‌های جابه‌جایی
  useEffect(() => {
    let cancelled = false;

    const fetchInitialData = async () => {
      // اجازه می‌دهیم effect قبل از هر تغییر state از چرخه فعلی خارج شود.
      await Promise.resolve();

      if (!cancelled) {
        setLoading(true);
        setRelocationLoading(true);
      }

      if (roomId === null || roomId <= 0) {
        if (!cancelled) {
          setResponse(null);
          setError("شناسه اتاق معتبر نیست.");
          setLoading(false);
          setRelocationLoading(false);
        }
        return;
      }

      try {
        const result = await detailApi.details(roomId);
        if (!cancelled) {
          setResponse(result);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setResponse(null);
          setError(
            err instanceof Error
              ? err.message
              : "دریافت اطلاعات جزئیات اتاق ناموفق بود.",
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }

      try {
        const result = await detailApi.relocationRequests({
          direction: "ALL",
          status: "ALL",
          page: 1,
          pageSize: 100,
        });
        if (!cancelled) {
          setRelocationRequests(result);
          setRelocationError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setRelocationError(
            err instanceof Error
              ? err.message
              : "دریافت درخواست‌های جابه‌جایی ناموفق بود.",
          );
        }
      } finally {
        if (!cancelled) setRelocationLoading(false);
      }
    };

    void fetchInitialData();
    return () => {
      cancelled = true;
    };
  }, [roomId]);

  return {
    response,
    room: response?.room ?? null,
    beds: response?.beds ?? [],
    roommates: response?.roommates ?? [],
    reviews: response?.reviews ?? [],
    reviewStats: response?.reviewStats ?? null,

    loading,
    error,

    reservationLoading,
    reservationError,
    reservationResponse,
    cancelReservationResponse,
    reserveBed,
    cancelReservation,

    relocationRequests,
    relocationLoading,
    relocationError,
    relocationActionLoading,
    relocationActionError,
    relocationRequestResponse,
    relocationRespondResponse,
    relocationCancelResponse,
    loadRelocationRequests,
    createRelocationRequest,
    respondRelocationRequest,
    cancelRelocationRequest,

    refresh,
  };
}
