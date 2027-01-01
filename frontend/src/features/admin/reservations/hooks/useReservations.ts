"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { reservationsApi } from "../api/reservationsApi";
import type {
  Reservation,
  ReservationFilters,
} from "../types/reservation.types";

const PAGE_SIZE = 20;

export function useReservations() {
  const [reservations, setReservations] = useState<Reservation[]>([]);
  const [filters, setFilters] = useState<ReservationFilters>({
    search: "", status: "all", compatibility: "all",
  });
  const [selectedReservation, setSelectedReservation] = useState<Reservation | null>(null);
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [totalCount, setTotalCount] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [nextPage, setNextPage] = useState<number | null>(null);
  const [previousPage, setPreviousPage] = useState<number | null>(null);
  const requestId = useRef(0);

  const loadReservations = useCallback(async (showLoading = true) => {
    const currentRequest = ++requestId.current;
    if (showLoading) setLoading(true);
    try {
      const response = await reservationsApi.list({
        status: filters.status,
        page,
        pageSize: PAGE_SIZE,
        search: filters.search.trim() || undefined,
        compatibility: "all",
      });
      if (currentRequest !== requestId.current) return;
      setReservations(response.reservations);
      setTotalCount(response.count);
      setTotalPages(response.totalPages || 1);
      setNextPage(response.nextPage);
      setPreviousPage(response.previousPage);
      setError(null);
    } catch (err) {
      if (currentRequest !== requestId.current) return;
      setError(err instanceof Error ? err.message : "دریافت رزروها ناموفق بود.");
    } finally {
      if (currentRequest === requestId.current) setLoading(false);
    }
  }, [filters.status, filters.search, page]);

  useEffect(() => {
    let cancelled = false;
    const currentRequest = ++requestId.current;
    const fetchReservations = async () => {
      try {
        const response = await reservationsApi.list({
          status: filters.status,
          page,
          pageSize: PAGE_SIZE,
          search: filters.search.trim() || undefined,
          compatibility: "all",
        });
        if (cancelled || currentRequest !== requestId.current) return;
        setReservations(response.reservations);
        setTotalCount(response.count);
        setTotalPages(response.totalPages || 1);
        setNextPage(response.nextPage);
        setPreviousPage(response.previousPage);
        setError(null);
      } catch (err) {
        if (!cancelled && currentRequest === requestId.current) {
          setError(err instanceof Error ? err.message : "دریافت رزروها ناموفق بود.");
        }
      } finally {
        if (!cancelled && currentRequest === requestId.current) setLoading(false);
      }
    };
    void fetchReservations();
    return () => { cancelled = true; };
  }, [filters.status, filters.search, page]);

  const filteredReservations = reservations;
  const stats = useMemo(() => ({
    total: totalCount,
    pending: reservations.filter((item) => item.status === "pending").length,
    approved: reservations.filter((item) => item.status === "approved").length,
    rejected: reservations.filter((item) => item.status === "rejected").length,
  }), [reservations, totalCount]);

  const updateFilters = (values: Partial<ReservationFilters>) => {
    setFilters((current) => ({ ...current, ...values }));
    if (values.status !== undefined || values.search !== undefined) setPage(1);
  };

  const openDetails = (reservation: Reservation) => setSelectedReservation(reservation);
  const closeDetails = () => setSelectedReservation(null);

  const decideReservation = async (
    reservationId: number,
    decision: "approved" | "rejected",
    rejectionReason?: string,
  ): Promise<boolean> => {
    if (decision === "rejected" && !rejectionReason?.trim()) {
      setNotice("برای رد درخواست، دلیل رد را وارد کنید.");
      return false;
    }
    const current = reservations.find((item) => item.id === reservationId);
    if (!current || current.status !== "pending") {
      setNotice("این درخواست دیگر در وضعیت انتظار بررسی نیست.");
      return false;
    }
    setSaving(true);
    setError(null);
    try {
      await reservationsApi.review(reservationId, {
        status: decision,
        ...(decision === "rejected" ? { rejectionReason: rejectionReason!.trim() } : {}),
      });
      setNotice(decision === "approved" ? "درخواست رزرو تأیید شد." : "درخواست رزرو رد شد.");
      setSelectedReservation(null);
      await loadReservations(false);
      return true;
    } catch (err) {
      const message = err instanceof Error ? err.message : "ثبت نتیجه بررسی ناموفق بود.";
      setError(message);
      setNotice(message);
      return false;
    } finally {
      setSaving(false);
    }
  };

  const cancelReservation = async (reservationId: number, cancellationReason: string) => {
    setSaving(true);
    try {
      await reservationsApi.cancel(reservationId, { cancellationReason });
      setNotice("رزرو لغو شد.");
      await loadReservations(false);
      return true;
    } catch (err) {
      const message = err instanceof Error ? err.message : "لغو رزرو ناموفق بود.";
      setError(message);
      setNotice(message);
      return false;
    } finally {
      setSaving(false);
    }
  };

  const goToPage = (value: number) => setPage(Math.min(Math.max(value, 1), totalPages));
  const goToNextPage = () => { if (nextPage !== null) setPage(nextPage); };
  const goToPreviousPage = () => { if (previousPage !== null) setPage(previousPage); };

  return {
    reservations, filteredReservations, filters, stats, selectedReservation, notice,
    loading, saving, error, page, pageSize: PAGE_SIZE, totalCount, totalPages,
    nextPage, previousPage, setNotice, updateFilters, openDetails, closeDetails,
    decideReservation, cancelReservation, refresh: () => loadReservations(true),
    goToPage, goToNextPage, goToPreviousPage,
  };
}
