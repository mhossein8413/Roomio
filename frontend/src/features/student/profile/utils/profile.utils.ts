import type { ProfileData, LifestyleData } from "../types/profile.types";

export function getInitials(name: string): string {
  return name.trim().split(/\s+/).slice(0, 2).map(part => part[0]).join("");
}

export function calculateProfileCompletion(
  profile: ProfileData,
  lifestyle: LifestyleData,
): number {
  const values = [
    profile.major, profile.degree, profile.entryYear,
    ...lifestyle.preferences.map(item => item.selected),
    lifestyle.smoking, profile.description,
  ];
  const completed = values.filter(value => Boolean(value?.trim())).length
    + (lifestyle.sensitivities.length ? 1 : 0);
  return Math.round(completed / (values.length + 1) * 100);
}
