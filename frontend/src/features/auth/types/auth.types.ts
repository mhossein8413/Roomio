export type UserRole = "STUDENT" | "ORGANIZATION_ADMIN";

export interface AuthUser {
  id: number;
  username?: string;
  first_name: string;
  last_name: string;
  email: string;
  role: UserRole;
  profile_image?: string | null;
  organization?: number | null;
  must_change_password: boolean;
  must_complete_profile: boolean;
}

export interface RefreshResponse {
  success: boolean;
  message: string;
  code?: string;
  access: string;
}

export interface ApiErrorResponse {
  success: false;
  message: string;
  code?: string;
  errors?: Record<string, unknown>;
}

export interface LoginPayload {
  username?: string;
  email?: string;
  password: string;
}

export interface LoginResponse {
  success: boolean;
  message: string;
  user: AuthUser;
}

export interface StudentAcademicProfile {
  major: string | null;
  degree: string | null;
  entry_year: number | null;
  profile_image: string | null;
}

interface PrimaryOrganization {
  address: string;
  contact_email: string;
  contact_phone: string;
  description: string;
  id: number;
  is_active: boolean;
  name: string;
  type: string;
}

export interface Organization {
  id: number;
  name: string;
  type: string;
  is_active: boolean;
}

export interface MeResponse {
  success: boolean;
  message: string;
  code?: string;
  user: AuthUser;

  context?: {
    student?: {
      organizations: Organization[];
      profile_completion: {
        is_completed: boolean;
        missing_fields: string[];
      };
      student_profile?: StudentAcademicProfile | null;
    } | null;

    organization_admin?: {
      primary_organization: PrimaryOrganization;
    } | null;
  };
}
export interface ChangePasswordPayload {
  current_password: string;
  new_password: string;
  confirm_password: string;
}

export interface ChangePasswordResponse {
  success: boolean;
  message: string;
  code?: string;
  must_change_password: boolean;
}

export interface ProfileForm {
  sleepSchedule: string;
  cleanliness: string;
  noiseTolerance: string;
  studyHabit: string;
  socialPersonality: string;
  smoking: string;
  environmentalSensitivities: string[];
  description: string;
}

export const initialProfileForm: ProfileForm = {
  sleepSchedule: "",
  cleanliness: "",
  noiseTolerance: "",
  studyHabit: "",
  socialPersonality: "",
  smoking: "",
  environmentalSensitivities: [],
  description: "",
};
