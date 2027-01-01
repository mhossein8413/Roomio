
// ============================================
// Room Detail Types
// Based on backend Room Detail response
// ============================================

export type RoomGender = "MALE" | "FEMALE" | "MIXED" | string;

export type RoomAvailabilityStatus =
  | "AVAILABLE"
  | "PARTIALLY_OCCUPIED"
  | "FULL"
  | "UNAVAILABLE"
  | string;


export type StudentDegree =
  | "ASSOCIATE"
  | "BACHELOR"
  | "MASTER"
  | "PHD"
  | string;

export type SleepSchedule = string;
export type SmokingHabit = string;

// ============================================
// Amenities
// ============================================

export interface RoomAmenity {
  id: number | string;
  name: string;
  icon?: string | null;
  description?: string | null;
}

// ============================================
// Reviews
// ============================================

export interface RatingDistribution {
  "1": number;
  "2": number;
  "3": number;
  "4": number;
  "5": number;
}

export interface RoomReviewStats {
  averageRating: number;
  totalReviews: number;
  ratingDistribution: RatingDistribution;
}

export interface ReviewAuthor {
  id: number;
  fullName: string;
  avatarUrl: string | null;
}

export interface RoomReview {
  id: number;
  rating: number;
  comment: string | null;
  createdAt: string;
  author: ReviewAuthor;
}

// ============================================
// Roommate
// ============================================

export interface RoommateBed {
  id: number;
  bed_number: number | string;
}

export interface RoommateReservation {
  id: number;
  status: string;
  start_date: string | null;
  end_date: string | null;
}

export interface RoommateLifestyle {
  sleepSchedule: string | null;
  cleanlinessSensitivity: string | null;
  noiseTolerance: string | null;
  studyHabits: string | null;
  socialLevel: string | null;
  guestPolicy: string | null;
  smokingHabit: string | null;
  sensitivities: string[];
  interests: string[];
}

export interface RoommateReviewStats {
  averageRating: number;
  totalReviews: number;
}

export interface Roommate {
  id: number;
  first_name: string;
  last_name: string;
  full_name: string;
  studentNumber: string | null;
  major: string | null;
  degree: StudentDegree | null;
  entryYear: number | null;
  description: string | null;
  profileImage: string | null;

  bed: RoommateBed | null;
  reservation: RoommateReservation | null;
  lifestyle: RoommateLifestyle | null;

  compatibilityPercent: number | null;
  compatibilityReason: string | null;

  reviewStats: RoommateReviewStats | null;
  reviews: RoomReview[];
}

// ============================================
// Beds
// ============================================

export interface BedStudent {
  id: number;
  fullName: string;
  firstName: string;
  lastName: string;
  major: string | null;
  degree: StudentDegree | null;
  profileImage: string | null;
  compatibilityPercent: number | null;
}

export interface RoomBed {
  id: number;
  room_id: number;
  bed_number: number | string;
  description: string | null;
  status: BedStatus;
  student: BedStudent | null;
}

// ============================================
// AI Matching
// ============================================

export interface RoomAIMatching {
  roomCompatibilityPercent: number | null;
  roommateCompatibilityPercents: number[];
}

// ============================================
// Room
// ============================================

export interface RoomDetail {
  id: number;
  organization_id: number;
  building_id: number;
  block_id: number | null;

  room_number: string;
  floor_number: number;
  buildingName: string;
  organization_name: string;
  organization_address: string | null;

  description: string | null;
  area_sqm: number | null;

  gender: RoomGender;
  capacity: number;
  occupied_beds: number;
  pending_beds: number;
  available_beds: number;

  is_under_maintenance: boolean;
  has_balcony: boolean;
  has_private_bathroom: boolean;

  availability_status: RoomAvailabilityStatus;

  amenities: RoomAmenity[];
  accommodation_rules: string[];

  rating: number | null;
  review_count: number;

  reviewStats: RoomReviewStats | null;
  reviews: RoomReview[];

  roommates: Roommate[];
  beds: RoomBed[];

  aiMatching: RoomAIMatching | null;

  created_at: string;
  updated_at: string;
}

// ============================================
// API Response
// ============================================

export interface RoomDetailResponse {
  success: boolean;
  message: string;
  code: string;
  room: RoomDetail;
  beds: RoomBed[];
  roommates: Roommate[];
  reviewStats: RoomReviewStats | null;
  reviews: RoomReview[];
}

// ============================================
// API Params
// ============================================

export interface GetRoomDetailParams {
  roomId: number;
}


export interface RoomMeta {
  number: string;
  building: string;
  floor: string;
  side: string;
  genderLabel: string;
  campus: string;
  rating: number;
  ratingCount: number;
  updatedAt: string;
}

export interface Configuration {
  id: string;
  label: string;
  capacity: number;
  area: number;
  bunk: boolean;
  units?: import("../visual/roomFrontView").VisualUnit[];
}

export interface Bed {
  id: number;
  room_id: number;
  bed_number: string | number;
  description: string | null;
  status: BedStatus;
  student: BedStudent | null;

  label: string;
  name: string;
  major: string;
  photo: string | null;
  color: string;
}


export type BedStatus =
  | "available"
  | "occupied"
  | "pending"
  | "unavailable";

export type RoomDetailTab =
  | "overview"
  | "facilities"
  | "rules"
  | "reviews";

// ============================================
// Bed Reservation
// ============================================

export type BedReservationStatus =
  | "pending"
  | "approved"
  | "rejected"
  | "cancelled"
  | "completed";

export interface BedReservationPayload {
  bedId: number;
  startDate?: string;
  endDate?: string | null;
}

export interface BedReservationStudent {
  id: number;
  firstName: string;
  lastName: string;
  studentNumber?: string;
  phone?: string | null;
  email?: string | null;
  major?: string | null;
  degree?: StudentDegree | null;
  entryYear?: number | null;
  avatar?: string | null;
}

export interface BedReservationRoom {
  id: number;
  building: string;
  roomNumber: string;
  floor: number;
  capacity?: number;
  occupied?: number;
  availableBeds?: number;
  pending?: number;
}

export interface BedReservation {
  id: number;
  trackingCode: string;
  status: BedReservationStatus;
  bedId: number;
  bedNumber: string;
  startDate: string;
  endDate: string | null;
  student?: BedReservationStudent;
  room?: BedReservationRoom;
  requestedAt?: string;
  reviewedAt?: string | null;
  rejectionReason?: string | null;
  reviewedBy?: number | null;
  decisionNote?: string | null;
  cancelledBy?: number | null;
  cancelledAt?: string | null;
  cancellationReason?: string | null;
  createdAt?: string;
  updatedAt?: string;
}

export interface BedReservationResponse {
  success: boolean;
  message: string;
  code: "bed_reservation_created";
  reservation: BedReservation;
}

export interface CancelReservationResponse {
  success: boolean;
  message: string;
  code: "bed_reservation_cancelled";
  reservation: {
    id: number;
    status: "cancelled";
    bedId?: number;
    bedNumber?: string;
    cancellationReason?: string | null;
  };
}

// ============================================
// Relocation Request
// ============================================

export type RelocationStatus =
  | "waiting_student"
  | "pending"
  | "pending_admin"
  | "approved"
  | "rejected"
  | "cancelled"
  | "completed";

export type RelocationDirection = "sent" | "received";

export type RelocationStudentResponse =
  | "pending"
  | "accepted"
  | "rejected"
  | "not_required";

export interface RelocationRequestPayload {
  /** ID of the destination room containing requestedBedId. */
  roomId: number;
  requestedBedId: number;
  requestedMoveDate?: string | null;
  reason: string;
}

export interface RelocationStudentInfo {
  id: number;
  name: string;
  studentNumber?: string | null;
  avatar?: string | null;
  firstName?: string;
  lastName?: string;
  fullName?: string;
}

export interface RelocationLocation {
  bedId: number;
  building: string;
  roomNumber: string;
  floor: number;
  bedLabel: string;
}

export interface RelocationRequest {
  id: number;
  direction: RelocationDirection;
  status: RelocationStatus;
  targetBedStatus?: "available" | "occupied" | string;
  student: RelocationStudentInfo;
  currentLocation: RelocationLocation;
  targetLocation: RelocationLocation;
  description: string;
  reason?: string;
  createdAt: string;
  updatedAt?: string;
  requestedMoveDate?: string | null;
  adminNote?: string | null;
  targetStudentNote?: string | null;
  targetStudentResponse: RelocationStudentResponse;
}

export interface RelocationRequestResponse {
  success: boolean;
  message: string;
  code: "relocation_request_created";
  request: RelocationRequest;
}

export interface RelocationRequestsResponse {
  success: boolean;
  message?: string;
  code?: "relocation_requests_retrieved";
  count: number;
  page: number;
  pageSize: number;
  totalPages: number;
  nextPage: number | null;
  previousPage: number | null;
  requests: RelocationRequest[];
}

export interface RelocationRespondPayload {
  response: "ACCEPT" | "REJECT";
  note?: string;
}

export interface RelocationRespondResponse {
  success: boolean;
  message: string;
  code: "relocation_request_responded";
  request: RelocationRequest;
}

export interface RelocationCancelResponse {
  success: boolean;
  message: string;
  code: "relocation_request_cancelled";
  request: {
    id: number;
    direction?: "sent";
    status: "cancelled";
  };
}
