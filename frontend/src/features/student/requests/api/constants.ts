export const REQUEST_ENDPOINTS = {
  list: "/interactions/api/v1/relocation-requests/",
  create: "/interactions/api/v1/relocation-requests/",
  respond: (id: number) => `/interactions/api/v1/relocation-requests/${id}/respond/`,
  cancel: (id: number) => `/interactions/api/v1/relocation-requests/${id}/cancel/`,
} as const;

export const REQUESTS_PAGE_SIZE = 50;
