export type StudentStatus = "active" | "inactive" | "suspended";
export type StudentGender = "male" | "female";
export type AccommodationStatus =
  | "accommodated"
  | "waiting"
  | "not-accommodated";

export type StudentDegree =
  | "ASSOCIATE"
  | "BACHELOR"
  | "MASTER"
  | "DOCTORATE"
  | string;

export interface Student {
  id: string;
  studentNumber: string;
  firstName: string;
  lastName: string;
  email: string;
  phone: string;
  gender: StudentGender;
  major: string;
  degree: StudentDegree;
  entryYear: number;
  status: StudentStatus;
  accommodationStatus: AccommodationStatus;
  buildingName?: string;
  roomNumber?: string;
  createdAt: string;
}

export interface BackendStudent {
  id: string | number;
  studentNumber: string;
  firstName: string;
  lastName: string;
  email: string;
  phone: string;
  gender: StudentGender;
  major: string;
  degree: StudentDegree;
  entryYear: number;
  status: StudentStatus;
  accommodationStatus: AccommodationStatus;
  createdAt: string;
  [key: string]: unknown;
}

export interface StudentListResponse {
  success?: boolean;
  code?: string;
  count: number;
  page: number;
  pageSize: number;
  totalPages: number;
  nextPage: number | null;
  previousPage: number | null;
  students: BackendStudent[];
}

export interface StudentFormValues {
  studentNumber: string;
  nationalId: string;
  firstName: string;
  lastName: string;
  email: string;
  phone: string;
  gender: StudentGender;
  major: string;
  degree: StudentDegree;
  entryYear: number;
  status: StudentStatus;
}

export interface CreateStudentPayload {
  firstName: string;
  lastName: string;
  studentNumber: string;
  nationalId: string;
  phone: string;
  email: string;
  gender: StudentGender;
  major: string;
  degree: StudentDegree;
  entryYear: number;
  status: StudentStatus;
}

export type UpdateStudentPayload = Partial<
  Omit<CreateStudentPayload, "nationalId">
>;

export interface StudentListParams {
  page: number;
  pageSize: number;
  search?: string;
  status?: StudentStatus | "all";
  accommodationStatus?: AccommodationStatus | "all";
  gender?: StudentGender | "all";
}
