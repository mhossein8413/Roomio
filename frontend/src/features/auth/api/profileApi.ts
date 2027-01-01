import { apiClient } from "@/src/lib/api/client";
import { AUTH_ENDPOINTS } from "@/src/lib/api/constants";
import type { ProfileForm, StudentAcademicProfile } from "../types/auth.types";

// مقادیر فارسی فرم به مقادیر API
const sleepSchedule: Record<string, string> = {
  "سحرخیز": "EARLY_SLEEPER",
  "شب‌زنده‌دار": "NIGHT_OWL",
  "معمولی": "NORMAL",
  "متغیر": "VARIABLE",
};
const cleanliness: Record<string, number> = {
  "خیلی زیاد": 5,
  "زیاد": 4,
  "متوسط": 3,
  "کم": 2,
};
const noiseTolerance: Record<string, number> = {
  "بسیار کم": 1,
  "کم": 2,
  "متوسط": 3,
  "زیاد": 4,
};
const socialLevel: Record<string, number> = {
  "درون‌گرا": 1,
  "متعادل": 3,
  "برون‌گرا": 5,
};
const smokingHabit: Record<string, string> = {
  "مصرف نمی‌کنم": "NONE",
  "مصرف می‌کنم": "YES",
  "ترجیح می‌دهم پاسخ ندهم": "PREFER_NOT_TO_SAY",
};

export async function completeStudentProfile(
  academic: StudentAcademicProfile,
  form: ProfileForm,
  photo: File | null
) {
  const profile = {
    major: academic.major,
    degree: academic.degree,
    entryYear: academic.entry_year,
    description: form.description.trim(),
  };
  const lifestyle = {
    sleepSchedule: sleepSchedule[form.sleepSchedule],
    cleanlinessSensitivity: cleanliness[form.cleanliness],
    noiseTolerance: noiseTolerance[form.noiseTolerance],
    studyHabits: form.studyHabit,
    socialLevel: socialLevel[form.socialPersonality],
    smokingHabit: smokingHabit[form.smoking],
    sensitivities: form.environmentalSensitivities.filter(
      (item) => item !== "هیچ‌کدام"
    ),
  };

  let body: FormData | { profile: typeof profile; lifestyle: typeof lifestyle } =
    { profile, lifestyle };

  if (photo) {
    body = new FormData();
    body.append("profile", JSON.stringify(profile));
    body.append("lifestyle", JSON.stringify(lifestyle));
    body.append("profileImage", photo);
  }

  const { data } = await apiClient.put<{ success: boolean; message?: string }>(
    AUTH_ENDPOINTS.studentProfile,
    body,
    // برای FormData باید boundary را خود مرورگر تنظیم کند.
    photo ? { headers: { "Content-Type": undefined } } : undefined
  );

  if (!data.success) {
    throw new Error(data.message || "ثبت پروفایل ناموفق بود.");
  }
}
