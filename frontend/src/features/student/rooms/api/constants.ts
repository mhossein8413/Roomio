export const ROOMS_ENDPOINTS = {
  rooms: "/dormitories/api/v1/rooms/",
  blockOptions: (organizationId: number) =>
    `/dormitories/api/v1/organizations/${organizationId}/blocks/options/`,
};