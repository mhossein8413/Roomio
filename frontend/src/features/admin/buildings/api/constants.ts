export const BUILDING_ENDPOINTS = {
  blocks: (org: number) => `/dormitories/api/v1/organizations/${org}/blocks/`,
  block: (org: number, id: string) => `/dormitories/api/v1/organizations/${org}/blocks/${id}/`,
  rooms: (org: number, block: string) => `/dormitories/api/v1/organizations/${org}/blocks/${block}/rooms/`,
  room: (org: number, block: string, room: string) => `/dormitories/api/v1/organizations/${org}/blocks/${block}/rooms/${room}/`,
};
