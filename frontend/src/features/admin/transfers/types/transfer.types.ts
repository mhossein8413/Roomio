export type TransferStatus = "pending" | "approved" | "rejected";
export interface TransferRequest {
 id: number;
 student: { id: number; name: string; studentNumber: string; phone?: string | null; avatar?: string | null };
 currentRoom: { building: string; roomNumber: string; floor: number; bedNumber?: string | null };
 targetRoom: { building: string; roomNumber: string; floor: number; bedNumber?: string | null };
 reason: string; description: string; status: TransferStatus; adminNote?: string | null;
 createdAt: number; reviewedAt?: number | null;
}
export interface TransferListResponse {
 success: boolean; code?: string; count: number; page: number; pageSize: number; totalPages: number;
 nextPage: number | null; previousPage: number | null; transfers: Array<{
 id: number; student?: Partial<TransferRequest["student"]>;
 currentRoom?: Partial<TransferRequest["currentRoom"]>;
 targetRoom?: Partial<TransferRequest["targetRoom"]>;
 reason?: string; description?: string; status: string; adminNote?: string | null; createdAt: number | string; reviewedAt?: number | string | null;
 }>;
}
export interface TransferStatsData { total: number; pending: number; approved: number; rejected: number; }
