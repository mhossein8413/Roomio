export const RESERVATION_ENDPOINTS = {
  organizationReservations: (organizationId: number) =>
    `/allocations/api/v1/organizations/${organizationId}/reservations/`,
  organizationReservation: (organizationId: number, reservationId: number) =>
    `/allocations/api/v1/organizations/${organizationId}/reservations/${reservationId}/`,
  reviewReservation: (organizationId: number, reservationId: number) =>
    `/allocations/api/v1/organizations/${organizationId}/reservations/${reservationId}/review/`,
  cancelReservation: (organizationId: number, reservationId: number) =>
    `/allocations/api/v1/organizations/${organizationId}/reservations/${reservationId}/cancel/`,
} as const;

export const RESERVATION_QUERY = {
  list: (params: {
    status: string;
    page: number;
    pageSize: number;
    search?: string;
    compatibility?: "all";
  }) => params,
} as const;
