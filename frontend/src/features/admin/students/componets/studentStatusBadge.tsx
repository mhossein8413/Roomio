import type { StudentStatus, AccommodationStatus } from "../types/student.types";
import { studentStatusLabels, accommodationStatusLabels } from "../utils/student.utils";

interface Props {
  status: StudentStatus | AccommodationStatus;
  type: "student" | "accommodation";
}

const styles: Record<StudentStatus | AccommodationStatus, string> = {
  active: "bg-emerald-500/10 text-emerald-600",
  inactive: "bg-gray-500/10 text-gray-500",
  suspended: "bg-red-500/10 text-red-500",
  accommodated: "bg-emerald-500/10 text-emerald-600",
  waiting: "bg-amber-500/10 text-amber-600",
  "not-accommodated": "bg-gray-500/10 text-gray-500",
};

export default function StudentStatusBadge({ status, type }: Props) {
  const label = type === "student"
    ? studentStatusLabels[status as StudentStatus]
    : accommodationStatusLabels[status as AccommodationStatus];
  return <span className={`inline-flex whitespace-nowrap rounded-lg px-2.5 py-1 text-xs font-medium ${styles[status]}`}>{label}</span>;
}
