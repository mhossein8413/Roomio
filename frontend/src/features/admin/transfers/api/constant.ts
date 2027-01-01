export const TRANSFERS_ENDPOINTS = {
 organizationTransfers: (organizationId: number) => `/interactions/api/v1/organizations/${organizationId}/relocation-requests/`,
 reviewTransfer: (organizationId: number, relocationRequestId: number) => `/interactions/api/v1/organizations/${organizationId}/relocation-requests/${relocationRequestId}/review/`,
} as const;
export const TRANSFERS_PAGE_SIZE = 20;
