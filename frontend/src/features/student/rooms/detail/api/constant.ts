export const ROOMDETAIL_ENDPOINTS = {
  roomDetails: (roomId: number) =>
    `/dormitories/api/v1/rooms/${roomId}/`,
  reserveBed: "/allocations/api/v1/reservations/",
  cancelReservation: (reservationId: number) =>
    `/allocations/api/v1/reservations/${reservationId}/cancel/`,
  relocationRequests: "/interactions/api/v1/relocation-requests/",
  respondRelocation: (requestId: number) =>
    `/interactions/api/v1/relocation-requests/${requestId}/respond/`,
  cancelRelocation: (requestId: number) =>
    `/interactions/api/v1/relocation-requests/${requestId}/cancel/`,
};