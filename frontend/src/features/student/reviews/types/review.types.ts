
export type Review = {
  id: number;
  rating: number;
  comment: string;
  createdAt: string;

  author: {
    id: number;
    fullName: string;
    avatarUrl: string | null;
  };

  context: {
    title: string;
    description: string;
  };
};

export type ReviewSort = "newest" | "oldest" | "highest" | "lowest";

export type ReviewFilters = {
  rating: "all" | "5" | "4" | "3" | "2" | "1";
  sort: ReviewSort;
};

export type ReviewStats = {
  averageRating: number;
  totalReviews: number;
  ratingDistribution: Record<1 | 2 | 3 | 4 | 5, number>;
};

export type MyReviewsResponse = {
  success: boolean;
  count: number;
  reviews: {
    id: number;
    rating: number;
    comment: string;
    createdAt: string;
    author: { id: number; name: string; avatar: string | null };
    context?: { roomNumber?: string; buildingName?: string } | null;
  }[];
};
