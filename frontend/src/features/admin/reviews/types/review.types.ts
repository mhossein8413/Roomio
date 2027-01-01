export type ReviewStatus = "published" | "hidden" | "pending";
export type ReviewRating = 1 | 2 | 3 | 4 | 5;
export type ReviewType = "room" | "person";
export interface Review {
  id: number;
  type: ReviewType;
  studentName: string;
  studentNumber: string;
  avatar?: string | null;
  rating: ReviewRating;
  comment: string;
  createdAt: string;
  status: ReviewStatus;
  roomNumber: string;
  buildingName: string;
  targetStudentName: string;
  targetStudentNumber: string;
  moderationNote?: string | null;
}
export type RoomReview = Review & { type: "room" };
export type PersonReview = Review & { type: "person" };
export type ReviewStatusFilter = ReviewStatus | "all";
export type ReviewTypeFilter = ReviewType | "all";
export type ReviewSortOption = "newest" | "oldest" | "highest" | "lowest";
export interface ReviewStatsData { total: number; average: number; published: number; pending: number; hidden: number; }
export interface ReviewListResponse {
  success: boolean;
  code?: string;
  stats: ReviewStatsData;
  count: number;
  page: number;
  pageSize: number;
  totalPages: number;
  nextPage: number | null;
  previousPage: number | null;
  reviews: Array<Partial<Review> & { id: number; type: ReviewType; rating: number; status: ReviewStatus }>;
}
export interface ReviewModerationPayload { status: ReviewStatus; moderationNote?: string; }
