
import type {
  AuthUser,
  MeResponse,
} from "@/src/features/auth/types/auth.types";

export type AdminOrganization = NonNullable<
  NonNullable<
    NonNullable<MeResponse["context"]>["organization_admin"]
  >["primary_organization"]
>;

export interface AdminProfileData {
  user: AuthUser;
  organization: AdminOrganization | null;
}

export type AdminProfileStatus =
  | "loading"
  | "success"
  | "error";
