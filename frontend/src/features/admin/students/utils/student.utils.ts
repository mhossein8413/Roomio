
import type {
  StudentStatus,
  AccommodationStatus,
} from "../types/student.types";

export const studentStatusLabels: Record<StudentStatus, string> = {
  active: "فعال",
  inactive: "غیرفعال",
  suspended: "تعلیق شده",
};

export const accommodationStatusLabels: Record<
  AccommodationStatus,
  string
> = {
  accommodated: "اسکان یافته",
  waiting: "در انتظار اسکان",
  "not-accommodated": "بدون اسکان",
};
