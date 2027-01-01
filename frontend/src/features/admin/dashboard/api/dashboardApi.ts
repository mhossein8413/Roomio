import { apiClient } from "@/src/lib/api/client";
import { useAuthStore } from "@/src/features/auth/contexts/authContext";
import { DASHBOARD_ENDPOINTS } from "../constants/dashboardEndpoints";
import type { OrganizationDashboardResponse } from "../types/dashboard.types";

function getOrganizationId(): number {
  const raw = useAuthStore.getState().organization?.id;
  const id = Number(raw);
  if (!raw || !Number.isInteger(id) || id <= 0) {
    throw new Error("شناسه مجموعه در اطلاعات کاربر معتبر نیست.");
  }
  return id;
}

export const dashboardApi = {
  async getOrganizationOverview() {
    const { data } = await apiClient.get<OrganizationDashboardResponse>(
      DASHBOARD_ENDPOINTS.organizationOverview(getOrganizationId()),
    );
    if (!data?.dashboard) throw new Error("پاسخ داشبورد مجموعه معتبر نیست.");
    return data.dashboard;
  },
};
