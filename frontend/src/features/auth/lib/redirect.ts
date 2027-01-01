import type { AuthUser } from "../types/auth.types";

// ترتیب مراحل: تغییر رمز، تکمیل پروفایل (فقط دانشجو)، سپس داشبورد
export function getHomePath(user: AuthUser) {
  if (user.must_change_password) return "/change-password";
  if (user.role === "ORGANIZATION_ADMIN") return "/admin/dashboard";
  if (user.must_complete_profile) return "/complete-profile";
  return "/dashboard";
}
