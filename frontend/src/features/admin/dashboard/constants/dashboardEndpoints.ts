export const DASHBOARD_ENDPOINTS = {
  organizationOverview: (organizationId: number) =>
    `/tenants/api/v1/organizations/${organizationId}/dashboard/overview/`,
} as const;
