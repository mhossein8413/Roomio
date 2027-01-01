"use client";

import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
} from "react";

import { requestApi } from "../api/requestApi";
import { errorMessage } from "@/src/lib/shared/fetchAllPages";
import type {
  CreateRequestPayload,
  RequestDirection,
  TransferRequest,
} from "../types/request.types";

export type RequestTab = "all" | RequestDirection;

type RequestsContextType = {
  requests: TransferRequest[];
  activeTab: RequestTab;
  setActiveTab: (tab: RequestTab) => void;
  filteredRequests: TransferRequest[];
  selectedRequest: TransferRequest | null;
  setSelectedRequest: (request: TransferRequest | null) => void;
  loading: boolean;
  saving: boolean;
  error: string;
  refresh: () => Promise<void>;
  addRequest: (input: CreateRequestPayload) => Promise<void>;
  cancelRequest: (id: number) => Promise<void>;
  respondToRequest: (id: number, accepted: boolean) => Promise<void>;
};

const RequestsContext = createContext<RequestsContextType | null>(null);

export function RequestsProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  const [requests, setRequests] = useState<TransferRequest[]>([]);
  const [activeTab, setActiveTab] = useState<RequestTab>("all");
  const [selectedRequest, setSelectedRequest] =
    useState<TransferRequest | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  // خطا در state نگه داشته می‌شود و این تابع reject نمی‌شود.
  const refresh = useCallback(async () => {
    try {
      const result = await requestApi.list();
      setRequests(result);
      setError("");
    } catch (e) {
      setError(errorMessage(e, "دریافت درخواست‌ها ناموفق بود."));
    } finally {
      setLoading(false);
    }
  }, []);

  const filteredRequests = useMemo(
    () =>
      activeTab === "all"
        ? requests
        : requests.filter((request) => request.direction === activeTab),
    [activeTab, requests],
  );

  // خطای عملیات به فراخواننده برمی‌گردد تا همان‌جا نمایش داده شود.
  const run = useCallback(
    async (action: () => Promise<void>) => {
      setSaving(true);
      try {
        await action();
        await refresh();
      } finally {
        setSaving(false);
      }
    },
    [refresh],
  );

  const addRequest = useCallback(
    (input: CreateRequestPayload) => run(() => requestApi.create(input)),
    [run],
  );
  const cancelRequest = useCallback(
    (id: number) => run(() => requestApi.cancel(id)),
    [run],
  );
  const respondToRequest = useCallback(
    (id: number, accepted: boolean) => run(() => requestApi.respond(id, accepted)),
    [run],
  );

  const value: RequestsContextType = {
    requests,
    activeTab,
    setActiveTab,
    filteredRequests,
    selectedRequest,
    setSelectedRequest,
    loading,
    saving,
    error,
    refresh,
    addRequest,
    cancelRequest,
    respondToRequest,
  };

  return (
    <RequestsContext.Provider value={value}>
      {children}
    </RequestsContext.Provider>
  );
}

export function useRequestsContext() {
  const context = useContext(RequestsContext);

  if (!context) {
    throw new Error(
      "useRequestsContext must be used inside RequestsProvider",
    );
  }

  return context;
}