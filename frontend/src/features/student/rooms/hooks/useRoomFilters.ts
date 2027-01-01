
"use client";

import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";

import { roomsApi } from "../api/roomsListApi";
import { useAuthStore } from "@/src/features/auth/contexts/authContext";

import type {
  Room,
  RoomFiltersState,
  RoomSortOption,
  RoomView,
} from "../types/room.types";

const initialFilters: RoomFiltersState = {
  search: "",
  building: "all",
  floor: "all",
  capacity: null,
  status: "all",
  balcony: false,
  privateBath: false,
};

const PAGE_SIZE = 12;

function getErrorMessage(error: unknown): string {
  if (
    typeof error === "object" &&
    error !== null &&
    "response" in error
  ) {
    const response = (
      error as {
        response?: {
          data?: {
            message?: string;
            detail?: string;
          };
        };
      }
    ).response;

    return (
      response?.data?.message ||
      response?.data?.detail ||
      "خطا در دریافت اطلاعات از سرور."
    );
  }

  return error instanceof Error
    ? error.message
    : "خطای نامشخصی رخ داده است.";
}

export function useRoomFilters() {
  // دریافت اطلاعات کاربر از Auth Store
  const { user, status } = useAuthStore();

  // مطابق ساختار فعلی پروژه
  const organizationId = Number(user?.organization);

  const isOrganizationReady =
    status === "authenticated" &&
    Number.isInteger(organizationId) &&
    organizationId > 0;

  const [filters, setFilters] =
    useState<RoomFiltersState>(initialFilters);

  const [sortBy, setSortBy] =
    useState<RoomSortOption>("newest");

  const [view, setView] =
    useState<RoomView>("grid");

  const [rooms, setRooms] = useState<Room[]>([]);

  const [blocks, setBlocks] = useState<
    Awaited<
      ReturnType<typeof roomsApi.blockOptions>
    >["blocks"]
  >([]);

  const [blocksLoading, setBlocksLoading] =
    useState(true);

  const [blocksError, setBlocksError] =
    useState<string | null>(null);

  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [count, setCount] = useState(0);

  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const requestIdRef = useRef(0);

  // دریافت ساختمان‌های سازمان
  const fetchBlocks = useCallback(async () => {
    if (!isOrganizationReady) {
      setBlocks([]);
      setBlocksError(
        status === "authenticated"
          ? "شناسه سازمان معتبر نیست."
          : "اطلاعات کاربر هنوز دریافت نشده است."
      );
      setBlocksLoading(false);
      return;
    }

    setBlocksLoading(true);
    setBlocksError(null);

    try {
      const response = await roomsApi.blockOptions(
        organizationId
      );

      setBlocks(response.blocks);
    } catch (err) {
      setBlocks([]);
      setBlocksError(getErrorMessage(err));
    } finally {
      setBlocksLoading(false);
    }
  }, [organizationId, isOrganizationReady, status]);

  // دریافت اولیه ساختمان‌ها
  useEffect(() => {
    let cancelled = false;

    const loadBlocks = async () => {
      if (!isOrganizationReady) {
        setBlocks([]);
        setBlocksLoading(status !== "authenticated");
        setBlocksError(
          status === "authenticated"
            ? "شناسه سازمان معتبر نیست."
            : null
        );
        return;
      }

      try {
        const response = await roomsApi.blockOptions(
          organizationId
        );

        if (!cancelled) {
          setBlocks(response.blocks);
          setBlocksError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setBlocks([]);
          setBlocksError(getErrorMessage(err));
        }
      } finally {
        if (!cancelled) {
          setBlocksLoading(false);
        }
      }
    };

    void loadBlocks();

    return () => {
      cancelled = true;
    };
  }, [organizationId, isOrganizationReady, status]);

  // دریافت اتاق‌ها
  const fetchRooms = useCallback(
    async (targetPage: number) => {
      const requestId = ++requestIdRef.current;

      setIsLoading(true);
      setError(null);

      try {
        const response = await roomsApi.list({
          ...(filters.search.trim()
            ? { search: filters.search.trim() }
            : {}),

          ...(filters.building !== "all"
            ? { building: filters.building }
            : {}),

          ...(filters.floor !== "all"
            ? { floor: Number(filters.floor) }
            : {}),

          ...(filters.capacity !== null
            ? { capacity: filters.capacity }
            : {}),

          ...(filters.status !== "all"
            ? { status: filters.status }
            : {}),

          ...(filters.balcony
            ? { balcony: true }
            : {}),

          ...(filters.privateBath
            ? { private_bath: true }
            : {}),

          sort_by: sortBy,
          page: targetPage,
          page_size: PAGE_SIZE,
        });

        if (requestId !== requestIdRef.current) return;

        setRooms(response.rooms);
        setPage(response.page);
        setTotalPages(response.total_pages);
        setCount(response.count);
      } catch (err) {
        if (requestId !== requestIdRef.current) return;

        setRooms([]);
        setCount(0);
        setPage(1);
        setTotalPages(1);
        setError(getErrorMessage(err));
      } finally {
        if (requestId === requestIdRef.current) {
          setIsLoading(false);
        }
      }
    },
    [filters, sortBy]
  );

  // دریافت مجدد اتاق‌ها با تغییر فیلتر
  useEffect(() => {
    const timer = window.setTimeout(() => {
      void fetchRooms(1);
    }, 300);

    return () => window.clearTimeout(timer);
  }, [fetchRooms]);

  // تغییر فیلتر
  const updateFilter = useCallback(
    <K extends keyof RoomFiltersState>(
      key: K,
      value: RoomFiltersState[K]
    ) => {
      setFilters((previous) => {
        if (key === "building") {
          return {
            ...previous,
            building: value as string,
            floor: "all",
          };
        }

        return {
          ...previous,
          [key]: value,
        };
      });
    },
    []
  );

  // پاک کردن فیلترها
  const clearFilters = useCallback(() => {
    setFilters({ ...initialFilters });
  }, []);

  // تعداد فیلترهای فعال
  const activeFilterCount = useMemo(() => {
    return [
      filters.building !== "all",
      filters.floor !== "all",
      filters.capacity !== null,
      filters.status !== "all",
      filters.balcony,
      filters.privateBath,
    ].filter(Boolean).length;
  }, [filters]);

  // صفحه‌بندی
  const goToPage = useCallback(
    (targetPage: number) => {
      if (
        targetPage < 1 ||
        targetPage > totalPages ||
        targetPage === page
      ) {
        return;
      }

      void fetchRooms(targetPage);
    },
    [fetchRooms, page, totalPages]
  );

  return {
    filters,
    updateFilter,
    clearFilters,
    activeFilterCount,

    rooms,

    blocks,
    blocksLoading,
    blocksError,
    refreshBlocks: fetchBlocks,

    page,
    totalPages,
    count,
    goToPage,

    isLoading,
    error,

    sortBy,
    setSortBy,

    view,
    setView,
  };
}
