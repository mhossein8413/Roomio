import { apiClient } from "@/src/lib/api/client";
import { useAuthStore } from "@/src/features/auth/contexts/authContext";
import {
  type BackendStudent,
  type CreateStudentPayload,
  type StudentListParams,
  type StudentListResponse,
  type UpdateStudentPayload,
} from "../types/student.types";
import { STUDENT_ENDPOINTS, STUDENT_QUERY_DEFAULTS } from "./constant";

const getOrganizationId = (): number => {
  const id = useAuthStore.getState().organization?.id;
  if (!id) throw new Error("اطلاعات سازمان در دسترس نیست.");
  return id;
};

type ApiEnvelope<T> = {
  success?: boolean;
  code?: string;
  student?: T;
};

export const studentsApi = {
  async list(params: Partial<StudentListParams> = {}): Promise<StudentListResponse> {
    const organizationId = getOrganizationId();
    const query = {
      page: params.page ?? STUDENT_QUERY_DEFAULTS.page,
      pageSize: params.pageSize ?? STUDENT_QUERY_DEFAULTS.pageSize,
      ...(params.search?.trim() ? { search: params.search.trim() } : {}),
      ...(params.status && params.status !== "all" ? { status: params.status } : {}),
      ...(params.accommodationStatus && params.accommodationStatus !== "all"
        ? { accommodationStatus: params.accommodationStatus }
        : {}),
      ...(params.gender && params.gender !== "all" ? { gender: params.gender } : {}),
    };

    const { data } = await apiClient.get<StudentListResponse>(
      STUDENT_ENDPOINTS.list(organizationId),
      { params: query },
    );

    if (!data || !Array.isArray(data.students)) {
      throw new Error("ساختار پاسخ دریافتی برای فهرست دانشجویان معتبر نیست.");
    }
    return data;
  },

  async get(studentId: string): Promise<BackendStudent> {
    const organizationId = getOrganizationId();
    const { data } = await apiClient.get<ApiEnvelope<BackendStudent>>(
      STUDENT_ENDPOINTS.detail(organizationId, studentId),
    );
    if (!data?.student) throw new Error("اطلاعات دانشجو در پاسخ سرور موجود نیست.");
    return data.student;
  },

  async create(payload: CreateStudentPayload): Promise<BackendStudent> {
    const organizationId = getOrganizationId();
    const { data } = await apiClient.post<ApiEnvelope<BackendStudent>>(
      STUDENT_ENDPOINTS.list(organizationId),
      payload,
    );
    if (!data?.student) throw new Error("پاسخ ثبت دانشجو شامل اطلاعات دانشجو نیست.");
    return data.student;
  },

  async update(studentId: string, payload: UpdateStudentPayload): Promise<BackendStudent> {
    const organizationId = getOrganizationId();
    const { data } = await apiClient.patch<ApiEnvelope<BackendStudent>>(
      STUDENT_ENDPOINTS.detail(organizationId, studentId),
      payload,
    );
    if (!data?.student) throw new Error("پاسخ ویرایش دانشجو معتبر نیست.");
    return data.student;
  },

  async remove(studentId: string) {
    const organizationId = getOrganizationId();
    const { data } = await apiClient.delete(
      STUDENT_ENDPOINTS.detail(organizationId, studentId),
    );
    return data;
  },

  async block(studentId: string) {
    const organizationId = getOrganizationId();
    const { data } = await apiClient.post(
      STUDENT_ENDPOINTS.block(organizationId, studentId),
      {},
    );
    return data;
  },

  async unblock(studentId: string) {
    const organizationId = getOrganizationId();
    const { data } = await apiClient.post(
      STUDENT_ENDPOINTS.unblock(organizationId, studentId),
      {},
    );
    return data;
  },
};
