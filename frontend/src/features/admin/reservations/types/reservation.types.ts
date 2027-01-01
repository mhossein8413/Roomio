export type ReservationStatus =
  | "pending"
  | "approved"
  | "rejected"
  | "cancelled"
  | "completed";

export type CompatibilityLevel = "excellent" | "good" | "moderate" | "low";

export interface ReservationStudent {
  id: number;
  firstName: string;
  lastName: string;
  studentNumber: string;
  phone: string;
  email: string;
  major: string;
  degree: string;
  entryYear: number;
  avatar: string | null;
  lifestyle: {
    sleepSchedule?: string | null;
    cleanliness?: string | null;
    noiseTolerance?: string | null;
    studyHabit?: string | null;
    socialPersonality?: string | null;
    smoking?: string | null;
    sensitivities?: string[] | null;
  } | null;
}

export interface ReservationRoom {
  id: number;
  building: string;
  roomNumber: string;
  floor: number;
  capacity: number;
  occupied: number;
  availableBeds: number;
  configuration: string | null;
  pending: number;
}

export interface ReservationCompatibility {
  score: number;
  level: CompatibilityLevel;
  summary: string;
  factors: Array<{
    title: string;
    studentPreference: string;
    roomCondition: string;
    score: number;
  }>;
}

export interface Reservation {
  id: number;
  trackingCode: string;
  student: ReservationStudent;
  room: ReservationRoom;
  compatibility: ReservationCompatibility | null;
  status: ReservationStatus;
  requestedAt: string;
  reviewedAt?: string | null;
  rejectionReason?: string | null;
  bedId: number;
  bedNumber: string;
  startDate: string | null;
  endDate: string | null;
}

export interface ReservationFilters {
  search: string;
  status: ReservationStatus | "all";
  compatibility: "all";
}

export interface ReservationListResponse {
  success: boolean;
  code?: string;
  count: number;
  page: number;
  pageSize: number;
  totalPages: number;
  nextPage: number | null;
  previousPage: number | null;
  reservations: Reservation[];
}

export interface ReservationDetailResponse {
  success: boolean;
  code?: string;
  reservation: Partial<Reservation> & { id: number };
}

export interface ReviewReservationPayload {
  status: "approved" | "rejected";
  rejectionReason?: string;
}

export interface CancelReservationPayload {
  cancellationReason: string;
}
