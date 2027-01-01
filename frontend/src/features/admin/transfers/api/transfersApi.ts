import { apiClient } from "@/src/lib/api/client";
import { useAuthStore } from "@/src/features/auth/contexts/authContext";
import { TRANSFERS_ENDPOINTS } from "./constant";
import type { TransferListResponse, TransferStatus } from "../types/transfer.types";

function getOrganizationId(): number {
 const raw = useAuthStore.getState().organization?.id;
 const id = Number(raw);
 if (!raw || !Number.isInteger(id) || id <= 0) throw new Error("شناسه مجموعه در اطلاعات کاربر معتبر نیست.");
 return id;
}
export const transfersApi = {
 async list(params: { status: "all" | TransferStatus; page: number; pageSize: number; search: string }): Promise<TransferListResponse> {
  const { data } = await apiClient.get<TransferListResponse>(TRANSFERS_ENDPOINTS.organizationTransfers(getOrganizationId()), {
   params: { status: params.status, page: params.page, pageSize: params.pageSize, ...(params.search.trim() ? { search: params.search.trim() } : {}) }
  });
  if (!data || !Array.isArray(data.transfers)) throw new Error("ساختار پاسخ فهرست درخواست‌های جابه‌جایی معتبر نیست.");
  return data;
 },
 async review(id: number, status: Extract<TransferStatus, "approved" | "rejected">, adminNote: string) {
  const { data } = await apiClient.post(TRANSFERS_ENDPOINTS.reviewTransfer(getOrganizationId(), id), {
   status, ...(adminNote.trim() ? { adminNote: adminNote.trim() } : {})
  });
  return data;
 }
};
