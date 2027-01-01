import type { Configuration } from "../types/types";

export const configurations: Configuration[] = [
  {
    id: "single4",
    label: "۴ تخت یک‌نفره",
    capacity: 4,
    bunk: false,
    area: 32,
  },
  {
    id: "bunk4",
    label: "۴ تخت · ۲ دوطبقه",
    capacity: 4,
    bunk: true,
    area: 24,
  },
  {
    id: "bunk6",
    label: "۶ تخت · ۳ دوطبقه",
    capacity: 6,
    bunk: true,
    area: 38,
  },
  {
    id: "bunk8",
    label: "۸ تخت · ۴ دوطبقه",
    capacity: 8,
    bunk: true,
    area: 44,
  },
];