import type { BedStatus } from "../types/types";

export const statusInfo: Record<BedStatus, { label: string; color: string }> = {
  available: { label: "قابل انتخاب", color: "#71af94" },
  occupied: { label: "اشغال‌شده", color: "#7195c1" },
  pending: { label: "در انتظار تأیید", color: "#d4a268" },
  unavailable: { label: "غیرقابل انتخاب", color: "#a5adb5" },
};