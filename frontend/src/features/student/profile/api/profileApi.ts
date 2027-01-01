import { apiClient } from "@/src/lib/api/client";
import { STUDENT_PROFILE_ENDPOINT } from "./constants";
import type {
  StudentProfileResponse,
  StudentProfileSaveResponse,
} from "../types/profile.types";

export const profileApi = {
  async getProfile(): Promise<StudentProfileResponse> {
    const { data } = await apiClient.get<StudentProfileResponse>(STUDENT_PROFILE_ENDPOINT);
    if (!data.success) throw new Error(data.message || "دریافت پروفایل ناموفق بود.");
    return data;
  },

  async updateProfile(payload: {
    profile?: { description?: string };
    lifestyle?: {
      sleepSchedule?: string;
      cleanlinessSensitivity?: number;
      noiseTolerance?: number;
      studyHabits?: string;
      socialLevel?: number;
      smokingHabit?: string;
      sensitivities?: string[];
    };
  }): Promise<StudentProfileSaveResponse> {
    const { data } = await apiClient.patch<StudentProfileSaveResponse>(
      STUDENT_PROFILE_ENDPOINT, payload
    );
    if (!data.success) throw new Error(data.message || "ذخیره پروفایل ناموفق بود.");
    return data;
  },

  async updateAvatar(file: File): Promise<StudentProfileSaveResponse> {
    const body = new FormData();
    body.append("profileImage", file);
    const { data } = await apiClient.patch<StudentProfileSaveResponse>(
      STUDENT_PROFILE_ENDPOINT,
      body,
      { headers: { "Content-Type": undefined } }
    );
    if (!data.success) throw new Error(data.message || "بارگذاری تصویر ناموفق بود.");
    return data;
  },
};
