export const REVIEWS_ENDPOINTS = {
  organizationReviews: (organizationId: number) =>
    `/interactions/api/v1/organizations/${organizationId}/reviews/`,
  moderateReview: (organizationId: number, reviewType: "room" | "person", reviewId: number) =>
    `/interactions/api/v1/organizations/${organizationId}/reviews/${reviewType}/${reviewId}/moderation/`,
} as const;

export const REVIEWS_PAGE_SIZE = 20;
