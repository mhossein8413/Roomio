import { apiClient } from "@/src/lib/api/client";
import { REQUEST_ENDPOINTS, REQUESTS_PAGE_SIZE } from "./constants";
import type {
  CreateRequestPayload,
  RequestStatus,
  RequestsListResponse,
  TransferRequest,
} from "../types/request.types";

function formatDate(value: string | number): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "" : date.toLocaleDateString("fa-IR");
}

export const requestApi = {
  async list(): Promise<TransferRequest[]> {
    const all: TransferRequest[] = [];
    let totalPages = 1;

    for (let page = 1; page <= totalPages; page++) {
      const { data } = await apiClient.get<RequestsListResponse>(REQUEST_ENDPOINTS.list, {
        params: { direction: "all", status: "all", page, pageSize: REQUESTS_PAGE_SIZE },
      });
      if (!data?.success || !Array.isArray(data.requests)) {
        throw new Error("پاسخ فهرست درخواست‌ها معتبر نیست.");
      }
      totalPages = data.totalPages ?? 1;
      all.push(
        ...data.requests.map((request) => ({
          ...request,
          status: request.status.toLowerCase() as RequestStatus,
          createdAt: formatDate(request.createdAt),
        })),
      );
    }
    return all;
  },

  async create(payload: CreateRequestPayload): Promise<void> {
    await apiClient.post(REQUEST_ENDPOINTS.create, payload);
  },

  async respond(id: number, accepted: boolean): Promise<void> {
    await apiClient.post(REQUEST_ENDPOINTS.respond(id), { accepted });
  },

  async cancel(id: number): Promise<void> {
    await apiClient.post(REQUEST_ENDPOINTS.cancel(id), {});
  },
};
