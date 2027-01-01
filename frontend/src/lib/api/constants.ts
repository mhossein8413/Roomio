//Base URL for API requests
export const API_BASE_URL = process.env.BACKEND_WS_URL || "" ;

export const TOKEN_KEYS = {
  access: "roomio_access",
  refresh: "roomio_refresh",
  role: "roomio_role",
} as const;
// کوکی‌های مراحل اجباری اولین ورود
export const FLAG_COOKIES = {
  mustChangePassword: "roomio_must_change_password",
  mustCompleteProfile: "roomio_must_complete_profile",
} as const;

export const AUTH_ENDPOINTS = {
  login: "/accounts/api/v1/login/",
  refresh: "/accounts/api/v1/refresh/",
  me: "/accounts/api/v1/me/",
  changePassword: "/accounts/api/v1/change-password/",
  studentProfile: "/students/api/v1/profile/",
} as const;

export const STUDENT_ENDPOINTS = {
  list: (organizationId: number) =>
    `/students/api/v1/organizations/${organizationId}/students/`,
  create: (organizationId: number) =>
    `/students/api/v1/organizations/${organizationId}/students/`,
} as const;

export const DORMITORY_ENDPOINTS = {
  blocks: (organizationId: number) =>
    `/dormitories/api/v1/organizations/${organizationId}/blocks/`,

  rooms: (organizationId: number, blockId: number) =>
    `/dormitories/api/v1/organizations/${organizationId}/blocks/${blockId}/rooms/`,

  beds: (organizationId: number, blockId: number, roomId: number) =>
    `/dormitories/api/v1/organizations/${organizationId}/blocks/${blockId}/rooms/${roomId}/beds/`,
} as const;

export const ROLES = {
  ORGANIZATION_ADMIN: "ORGANIZATION_ADMIN",
  STUDENT: "STUDENT",
} as const;
