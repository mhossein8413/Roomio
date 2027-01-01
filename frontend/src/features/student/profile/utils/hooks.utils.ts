import { PROFILE_OPTIONS } from "../api/constants";

import type {
  ProfilePageData,
  StudentProfileResponse,
} from "../types/profile.types";

import {
  degreeLabels,
  sleepLabels,
  smokingLabels,
} from "../lib/constant";

const reverse = (map: Record<string, string>, value: string) =>
  map[value] ?? value;

const numericLabel = (value: number | null, labels: string[]) =>
  value == null ? "" : labels[value] ?? "";

export function toPageData(
  data: StudentProfileResponse
): ProfilePageData {
  const p = data.profile;
  const l = data.lifestyle;
  const r = data.residence;

  const prefs = [
    {
      key: "sleep" as const,
      title: "برنامه خواب",
      options: [...PROFILE_OPTIONS.sleep],
      selected: reverse(sleepLabels, l.sleep_schedule ?? ""),
      icon: "moon",
    },
    {
      key: "cleanliness" as const,
      title: "حساسیت به نظافت",
      options: [...PROFILE_OPTIONS.cleanliness],
      selected: numericLabel(
        l.cleanliness_sensitivity,
        ["", "", "کم", "متوسط", "زیاد", "خیلی زیاد"]
      ),
      icon: "sparkles",
    },
    {
      key: "noise" as const,
      title: "تحمل سروصدا",
      options: [...PROFILE_OPTIONS.noise],
      selected: numericLabel(
        l.noise_tolerance,
        ["بسیار کم", "کم", "متوسط", "زیاد"]
      ),
      icon: "volume-2",
    },
    {
      key: "study" as const,
      title: "عادت مطالعه",
      options: [...PROFILE_OPTIONS.study],
      selected: l.study_habits ?? "",
      icon: "book-open",
    },
    {
      key: "social" as const,
      title: "روحیه اجتماعی",
      options: [...PROFILE_OPTIONS.social],
      selected:
        l.social_level == null
          ? ""
          : (
              {
                1: "درون‌گرا",
                3: "متعادل",
                5: "برون‌گرا",
              } as Record<number, string>
            )[l.social_level] ?? "",
      icon: "users",
    },
  ];

  const required = [
    p.major,
    p.degree,
    p.entry_year,
    l.sleep_schedule,
    l.cleanliness_sensitivity,
    l.noise_tolerance,
    l.study_habits,
    l.social_level,
    l.smoking_habit,
    p.description,
  ];

  const done =
    required.filter(
      (v) =>
        v !== null &&
        v !== undefined &&
        String(v).trim() !== ""
    ).length +
    ((l.sensitivities?.length ?? 0) > 0 ? 1 : 0);

  return {
    profile: {
      name: [p.first_name, p.last_name].filter(Boolean).join(" "),
      studentId: p.student_number ?? "",
      email: p.email ?? "",
      phone: p.phone_number ?? "",
      major: p.major ?? "",
      degree: p.degree
        ? degreeLabels[p.degree] ?? p.degree
        : "",
      gender:
        p.gender === "MALE"
          ? "مرد"
          : p.gender === "FEMALE"
            ? "زن"
            : p.gender ?? "",
      entryYear:
        p.entry_year == null ? "" : String(p.entry_year),
      avatar: p.profile_image,
      description: p.description ?? "",
    },

    lifestyle: {
      preferences: prefs,
      smoking: reverse(
        smokingLabels,
        l.smoking_habit ?? ""
      ),
      sensitivities: l.sensitivities ?? [],
    },

    // Residence information from backend
    residence: r
      ? {
          building: r.building ?? "",
          floor: String(r.floor ?? ""),
          room: String(r.room ?? ""),
          bed: String(r.bed ?? ""),
          status: r.status,
        }
      : null,

    completion: Math.round((done / 11) * 100),
  };
}