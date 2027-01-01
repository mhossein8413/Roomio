
import axios from "axios";
import { apiClient } from "@/src/lib/api/client";
import { withServerMessage } from "@/src/lib/api/errors";
import { AUTH_ENDPOINTS } from "@/src/lib/api/constants";

import type {
  LoginPayload,
  LoginResponse,
  MeResponse,
  ChangePasswordPayload,
  ChangePasswordResponse,
} from "../types/auth.types";

export const authApi = {
  // Login through Next.js Route Handler
  login: async (payload: LoginPayload): Promise<LoginResponse> => {
    const identity = payload.email ?? payload.username;

    if (!identity) {
      throw new Error("نام کاربری یا ایمیل الزامی است.");
    }

    const { data } = await axios.post<LoginResponse>(
      "/api/auth/login",
      {
        identity,
        password: payload.password,
      },
      {
        withCredentials: true,
      }
    ).catch(withServerMessage);

    return data;
  },

  // Get authenticated user through BFF
  getMe: async (): Promise<MeResponse> => {
    const { data } = await apiClient.get<MeResponse>(
      AUTH_ENDPOINTS.me
    );

    return data;
  },

  // Change password through BFF
  changePassword: async (
    payload: ChangePasswordPayload
  ): Promise<ChangePasswordResponse> => {
    const { data } =
      await apiClient.post<ChangePasswordResponse>(
        AUTH_ENDPOINTS.changePassword,
        payload
      );

    return data;
  },
};
