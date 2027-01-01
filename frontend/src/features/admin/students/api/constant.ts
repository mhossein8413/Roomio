export const STUDENT_ENDPOINTS = {
  list: (organizationId: number) =>
    `/students/api/v1/organizations/${organizationId}/students/`,
  detail: (organizationId: number, studentId: string | number) =>
    `/students/api/v1/organizations/${organizationId}/students/${studentId}/`,
  block: (organizationId: number, studentId: string | number) =>
    `/students/api/v1/organizations/${organizationId}/students/${studentId}/block/`,
  unblock: (organizationId: number, studentId: string | number) =>
    `/students/api/v1/organizations/${organizationId}/students/${studentId}/unblock/`,
};

export const STUDENT_QUERY_DEFAULTS = {
  page: 1,
  pageSize: 10,
} as const;
