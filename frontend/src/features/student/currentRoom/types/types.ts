export type Roommate = {
  id: number;
  /** شناسه کاربر (users.id) — برای ثبت نظر هم‌اتاقی */
  userId: number;
  name: string;
  major: string;
  year: string;
  photo: string;
  compatibility: number;
  compatibilityReason: string;
  bed: string;
  traits: string[];
  online: boolean | null;
  bio: string;
  lifestyle: {
    sleep: string;
    cleanliness: string;
    study: string;
    social: string;
  };
  reviewScore: number;
  totalReviews: number;
  reviews: RoommateReview[];
};

export type RoommateReview = {
  id: number | string;
  roommateId: number;
  author: string;
  authorPhoto: string;
  rating: number;
  text: string;
  date: string;
};

export type ReceivedReview = {
  id: string | number;
  type: "about-me" | "about-room";
  title: string;
  subtitle: string;
  rating: number;
  text: string;
  author: string;
  authorPhoto: string;
  authorNote: string;
  createdAt?: string;
};

export type CurrentRoomInfo = {
  roomId: number;
  roomNumber: string;
  building: string;
  floor: string;
  side: string;
  campus: string;
  ownBed: string;
  ownBedLabel: string;
  ownBedNote: string;
  staySince: string;
  stayDays: number;
  averageRating: number;
  ratingCount: number;
  capacity: number;
  area: number;
  occupiedBeds: number;
  availableBeds: number;
  description: string;
  facilities: string[];
  amenities: Array<{ id?: number; code?: string; name: string; description?: string } | string>;
  accommodationRules: string[];
};

export type CurrentDialog =
  | { type: "profile"; roommate: Roommate }
  | { type: "roommate-reviews"; roommate: Roommate }
  | { type: "rate-roommate"; roommate: Roommate }
  | null;

export type MyRoomReview = {
  id: number;
  rating: number;
  comment: string;
  status: "pending" | "published" | "hidden" | string;
  createdAt?: string;
} | null;

export type QuickAccess = {
  chatEnabled?: boolean;
  chatMembersCount?: number | null;
  unreadMessageCount?: number | null;
  onlineCount?: number | null;
  relocationEnabled?: boolean;
  profileEnabled?: boolean;
};

export type CurrentRoomResponse = {
  success: boolean;
  message: string;
  code: string;

  reservation?: {
    id: number;
    status: string;
    start_date?: string;
    end_date?: string | null;
    startDate?: string;
    endDate?: string | null;
  };

  room?: Record<string, unknown>;
  bed?: Record<string, unknown>;

  stay?: {
    started_on?: string;
    days?: number;
  };

  /** بعضی پاسخ‌ها room_rating دارند، بعضی فقط reviewStats */
  room_rating?: {
    count?: number;
    average?: number;
    rating_distribution?: Record<string, number>;
  };
  roomRating?: {
    count?: number;
    average?: number;
    rating_distribution?: Record<string, number>;
  };

  roommates?: RawRoommate[];
  beds?: unknown[];
  reviewStats?: {
    totalReviews?: number;
    averageRating?: number;
    ratingDistribution?: Record<string, number>;
  };
  reviews?: unknown[];
  myRoomReview?: MyRoomReview;

  currentRoom: {
    roomId: number;
    roomNumber: string;
    buildingId?: number;
    buildingName: string;
    floor: number;
    floorLabel?: string;
    side?: string | null;
    campus?: string | null;
    organizationAddress?: string | null;
    genderLabel?: string | null;
    description?: string | null;
    area?: number | null;
    capacity?: number;
    occupiedBeds?: number;
    pendingBeds?: number;
    availableBeds?: number;
    facilities?: string[];
    amenities?: Array<{ id?: number; code?: string; name: string; description?: string } | string>;
    accommodationRules?: string[];
    rating?: number;
    ratingCount?: number;
    updatedAt?: string | null;
    compatibilityPercent?: number | null;
    compatibilityReason?: string | null;
  };

  myBed: {
    id: number;
    number?: string;
    bedNumber?: string;
    description?: string | null;
    status?: string;
    positionLabel?: string | null;
    label?: string;
    reservationId?: number;
    startDate?: string;
    endDate?: string | null;
  };

  roomMeta?: Record<string, unknown>;
  configuration?: {
    capacity?: number;
    area?: number;
    label?: string;
    bunk?: unknown | null;
  };
  roomAbout?: Record<string, unknown>;
  receivedReviews?: ReceivedReviewRaw[];
  quickAccess?: QuickAccess;
  presenceAvailable?: boolean;
  accommodationStatus?: string;
};

export type ReceivedReviewRaw = {
  id: string | number;
  type: "about-me" | "about-room" | string;
  title?: string;
  subtitle?: string;
  rating: number;
  text: string;
  author: string;
  authorPhoto?: string | null;
  authorNote?: string;
  createdAt?: string;
};

export type RawRoommate = {
  id: number;
  userId?: number;
  firstName?: string;
  lastName?: string;
  fullName?: string;
  studentNumber?: string;
  major?: string | null;
  degree?: string | null;
  entryYear?: number | null;
  description?: string | null;
  profileImage?: string | null;
  bedInfo?: { id?: number; number?: string; label?: string };
  bed?: { id?: number; number?: string; label?: string };
  reservation?: { id?: number; startDate?: string; endDate?: string | null };
  lifestyle?: {
    sleepSchedule?: string | null;
    cleanlinessSensitivity?: number | null;
    noiseTolerance?: number | null;
    studyHabits?: string | null;
    socialLevel?: number | null;
    guestPolicy?: string | null;
    smokingHabit?: string | null;
    sensitivities?: string[];
    interests?: string[];
  };
  compatibilityPercent?: number | null;
  compatibilityReason?: string | null;
  reviewStats?: {
    averageRating?: number;
    totalReviews?: number;
    ratingDistribution?: Record<string, number>;
  };
  reviews?: Array<{
    id?: number | string;
    rating?: number;
    comment?: string;
    text?: string;
    createdAt?: string;
    date?: string;
    author?: string | { fullName?: string; name?: string; avatarUrl?: string | null };
    authorPhoto?: string | null;
  }>;
  online?: boolean | null;
  presence?: { status?: string; lastSeenAt?: string | null };
};

export type CreateRoomReviewPayload = {
  rating: number;
  comment: string;
};

export type CreateStudentReviewPayload = {
  targetStudentId: number;
  rating: number;
  comment: string;
};

export type ReviewCreateResponse = {
  success: boolean;
  message: string;
  code: string;
  review?: {
    id: number;
    rating: number;
    comment: string;
    status: string;
    createdAt?: string;
    [key: string]: unknown;
  };
};
export type RoommateBed = {
  id: number;
  status: "occupied";
  label: string;
  name: string;
  major: string;
  photo: string;
  color: string;
};