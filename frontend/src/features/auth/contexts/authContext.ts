"use client";

import axios from "axios";
import { create } from "zustand";

import type { AuthUser, MeResponse } from "../types/auth.types";
import { authApi } from "../api/authApi";

// ============================================
// Organization Types
// ============================================

export interface PrimaryOrganization {
  address: string;
  contact_email: string;
  contact_phone: string;
  description: string;
  id: number;
  is_active: boolean;
  name: string;
  type: string;
}

// ============================================
// Auth State
// ============================================

type AuthState =
  | {
      status: "error";
      user: null;
      organization: null;
    }
  | {
      status: "loading";
      user: null;
      organization: null;
    }
  | {
      status: "unauthenticated";
      user: null;
      organization: null;
    }
  | {
      status: "authenticated";
      user: AuthUser;
      organization: PrimaryOrganization | null;
    };

// ============================================
// Auth Actions
// ============================================

interface AuthActions {
  setUser: (user: AuthUser | null) => void;

  login: (payload: {
    username?: string;
    email?: string;
    password: string;
  }) => Promise<AuthUser>;

  logout: () => Promise<void>;

  fetchMe: () => Promise<void>;

  initialize: () => Promise<void>;
}

type AuthStore = AuthState & AuthActions;

// ============================================
// User Validation
// ============================================

const isAllowedRole = (role: unknown): role is AuthUser["role"] => {
  return role === "STUDENT" || role === "ORGANIZATION_ADMIN";
};

// ============================================
// Extract Organization Context
// ============================================

const getOrganizationFromResponse = (
  response: MeResponse,
): PrimaryOrganization | null => {
  if (response.user.role !== "ORGANIZATION_ADMIN") {
    return null;
  }

  return response.context?.organization_admin?.primary_organization ?? null;
};

// ============================================
// Auth Store
// ============================================

export const useAuthStore = create<AuthStore>()((set, get) => ({
  // Initial State
  status: "loading",
  user: null,
  organization: null,

  // ------------------------------------------
  // Set User
  // ------------------------------------------
  setUser: (user) => {
    if (!user) {
      set({
        status: "unauthenticated",
        user: null,
        organization: null,
      });

      return;
    }

    set({
      status: "authenticated",
      user,
      organization: null,
    });
  },

  // ------------------------------------------
  // Login
  // ------------------------------------------

  login: async (payload) => {
    set({
      status: "loading",
      user: null,
      organization: null,
    });

    try {
      const response = await authApi.login(payload);
      if (!response.success || !response.user) {
        throw new Error(response.message || "ورود ناموفق بود");
      }

      const role = response.user.role;

      if (!isAllowedRole(role)) {
        throw new Error("این حساب اجازه ورود به پنل را ندارد.");
      }
      // Login response does not provide organization context.
      // Fetch the authenticated user's complete profile.
      const meResponse = await authApi.getMe();

      if (
        !meResponse.success ||
        !meResponse.user ||
        !isAllowedRole(meResponse.user.role)
      ) {
        throw new Error("دریافت اطلاعات حساب کاربری ناموفق بود.");
      }

      const authenticatedUser: AuthUser = {
        id: meResponse.user.id,
        username: meResponse.user.username,
        first_name: meResponse.user.first_name,
        last_name: meResponse.user.last_name,
        email: meResponse.user.email,
        role: meResponse.user.role,

        must_change_password: meResponse.user.must_change_password,
        must_complete_profile: meResponse.user.must_complete_profile,
      };

      const organization = getOrganizationFromResponse(meResponse);

      set({
        status: "authenticated",
        user: authenticatedUser,
        organization,
      });

      return authenticatedUser;
    } catch (error) {
      await get().logout();
      throw error;
    }
  },

  // ------------------------------------------
  // Logout
  // ------------------------------------------
  // اول کوکی‌ها پاک شوند، بعد وضعیت تغییر کند (جلوگیری از برگشت به داشبورد)
  logout: async () => {
    try {
      await fetch("/api/auth/logout", {
        method: "POST",
        credentials: "same-origin",
      });
    } finally {
      set({
        status: "unauthenticated",
        user: null,
        organization: null,
      });
    }
  },

  // ------------------------------------------
  // Fetch Current User
  // ------------------------------------------

  fetchMe: async () => {
    set({
      status: "loading",
      user: null,
      organization: null,
    });

    try {
      const response: MeResponse = await authApi.getMe();
      if (
        !response.success ||
        !response.user ||
        !isAllowedRole(response.user.role)
      ) {
        await get().logout();
        return;
      }

      const user: AuthUser = {
        id: response.user.id,
        username: response.user.username,
        first_name: response.user.first_name,
        last_name: response.user.last_name,
        email: response.user.email,
        role: response.user.role,
        profile_image: response.context?.student?.student_profile?.profile_image ?? null,
        organization: response.context?.student?.organizations[0].id ?? null,
        must_change_password: response.user.must_change_password,
        must_complete_profile: response.user.must_complete_profile,
      };

      const organization = getOrganizationFromResponse(response);

      set({
        status: "authenticated",
        user,
        organization,
      });
    } catch (error) {
      const code = axios.isAxiosError(error) ? error.response?.status : undefined;
      const reset = { user: null, organization: null } as const;
      set(
        code === 401 || code === 403
          ? { status: "unauthenticated", ...reset }
          : { status: "error", ...reset }
      );
    }
  },

  // ------------------------------------------
  // Initialize Authentication
  // ------------------------------------------
  initialize: async () => {
    set({
      status: "loading",
      user: null,
      organization: null,
    });

    await get().fetchMe();
  },
}));
