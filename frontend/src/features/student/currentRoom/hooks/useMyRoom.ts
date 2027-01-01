// src/features/student/currentRoom/hooks/useMyRoom.ts
"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { currentRoomApi } from "../api/currentRoomApi";
import type {
  CurrentDialog,
  CurrentRoomInfo,
  CurrentRoomResponse,
  MyRoomReview,
  QuickAccess,
  RawRoommate,
  ReceivedReview,
  ReceivedReviewRaw,
  Roommate,
  RoommateReview,
   RoommateBed
} from "../types/types";
import { toPersianNumber } from "../../rooms/utils/room.utils";

/* -------------------------------------------------------------------------- */
/*                                   Helpers                                  */
/* -------------------------------------------------------------------------- */

const EMPTY_ROOM: CurrentRoomInfo = {
  roomId: 0,
  roomNumber: "",
  building: "",
  floor: "",
  side: "",
  campus: "",
  ownBed: "",
  ownBedLabel: "",
  ownBedNote: "",
  staySince: "",
  stayDays: 0,
  averageRating: 0,
  ratingCount: 0,
  capacity: 0,
  area: 0,
  occupiedBeds: 0,
  availableBeds: 0,
  description: "",
  facilities: [],
  amenities: [],
  accommodationRules: [],
};



function mapRoommateReviews(
  rawReviews: RawRoommate["reviews"],
  roommateId: number,
): RoommateReview[] {
  if (!Array.isArray(rawReviews)) return [];

  return rawReviews.map((r, index) => {
    const authorObj =
      r.author && typeof r.author === "object" ? r.author : null;
    const authorName =
      (typeof r.author === "string" ? r.author : null) ||
      authorObj?.fullName ||
      authorObj?.name ||
      "ناشناس";
    const authorPhoto =
      r.authorPhoto ||
      authorObj?.avatarUrl ||
      "";

    return {
      id: r.id ?? `${roommateId}-${index}`,
      roommateId,
      author: authorName,
      authorPhoto: authorPhoto || "",
      rating: Number(r.rating ?? 0),
      text: r.comment || r.text || "",
      date: r.createdAt || r.date || "",
    };
  });
}

const mapRoommate = (raw: RawRoommate): Roommate => {
  const fullName =
    raw.fullName ||
    `${raw.firstName ?? ""} ${raw.lastName ?? ""}`.trim() ||
    "هم‌اتاقی";

  const lifestyle = raw.lifestyle ?? {};
  const bedSource = raw.bedInfo ?? raw.bed;
  const bedLabel =
    bedSource?.label ||
    (bedSource?.number ? `تخت ${bedSource.number}` : "") ||
    "";

  const traits: string[] = [];
  if (Array.isArray(lifestyle.interests) && lifestyle.interests.length > 0) {
    traits.push(...lifestyle.interests.slice(0, 4));
  } else if (
    Array.isArray(lifestyle.sensitivities) &&
    lifestyle.sensitivities.length > 0
  ) {
    traits.push(...lifestyle.sensitivities.slice(0, 4));
  }

  const online =
    typeof raw.online === "boolean"
      ? raw.online
      : raw.presence?.status === "ONLINE"
        ? true
        : raw.presence?.status === "OFFLINE"
          ? false
          : null;

  return {
    id: raw.id,
    userId: raw.userId ?? raw.id,
    name: fullName,
    major: raw.major ?? "",
    year: raw.entryYear
      ? `ورودی ${toPersianNumber(raw.entryYear)}`
      : "",
    photo: raw.profileImage ?? "",
    compatibility: raw.compatibilityPercent ?? 0,
    compatibilityReason: raw.compatibilityReason ?? "",
    bed: bedLabel,
    traits,
    online,
    bio: raw.description ?? "",
    lifestyle: {
      sleep: lifestyle.sleepSchedule ?? "",
      cleanliness:
        lifestyle.cleanlinessSensitivity != null
          ? `${toPersianNumber(lifestyle.cleanlinessSensitivity)} از ۵`
          : "",
      study: lifestyle.studyHabits ?? "",
      social:
        lifestyle.socialLevel != null
          ? `${toPersianNumber(lifestyle.socialLevel)} از ۵`
          : "",
    },
    reviewScore: raw.reviewStats?.averageRating ?? 0,
    totalReviews: raw.reviewStats?.totalReviews ?? 0,
    reviews: mapRoommateReviews(raw.reviews, raw.id),
  };
};

const roommateToBed = (r: Roommate): RoommateBed => ({
  id: r.id,
  status: "occupied",
  label: r.bed,
  name: r.name,
  major: r.major,
  photo: r.photo,
  color: "#7195c1",
});

function mapReceivedReview(raw: ReceivedReviewRaw): ReceivedReview {
  return {
    id: raw.id,
    type: raw.type === "about-room" ? "about-room" : "about-me",
    title: raw.title ?? (raw.type === "about-room" ? "نظر درباره اتاق" : "نظر درباره شما"),
    subtitle: raw.subtitle ?? "",
    rating: Number(raw.rating ?? 0),
    text: raw.text ?? "",
    author: raw.author ?? "",
    authorPhoto: raw.authorPhoto ?? "",
    authorNote: raw.authorNote ?? "",
    createdAt: raw.createdAt,
  };
}

function resolveAverageRating(data: CurrentRoomResponse): number {
  return (
    data.reviewStats?.averageRating ??
    data.room_rating?.average ??
    data.roomRating?.average ??
    data.currentRoom?.rating ??
    0
  );
}

function resolveRatingCount(data: CurrentRoomResponse): number {
  return (
    data.reviewStats?.totalReviews ??
    data.room_rating?.count ??
    data.roomRating?.count ??
    data.currentRoom?.ratingCount ??
    0
  );
}

/* -------------------------------------------------------------------------- */
/*                                   Hook                                     */
/* -------------------------------------------------------------------------- */

export function useMyRoom() {
  const [data, setData] = useState<CurrentRoomResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [dialog, setDialog] = useState<CurrentDialog>(null);
  const [roomRating, setRoomRating] = useState(0);
  const [roomComment, setRoomComment] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [toast, setToast] = useState("");

  const toastTimerRef = useRef<number | null>(null);

  const notify = useCallback((message: string) => {
    setToast(message);
    setDialog(null);

    if (toastTimerRef.current !== null) {
      window.clearTimeout(toastTimerRef.current);
    }

    toastTimerRef.current = window.setTimeout(() => {
      setToast("");
      toastTimerRef.current = null;
    }, 2800);
  }, []);

  useEffect(() => {
    return () => {
      if (toastTimerRef.current !== null) {
        window.clearTimeout(toastTimerRef.current);
      }
    };
  }, []);

  const loadCurrentRoom = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await currentRoomApi.currentRoom();
      setData(response);

      const existing = response.myRoomReview;
      if (existing && typeof existing === "object") {
        setRoomRating(Number(existing.rating) || 0);
        setRoomComment(existing.comment ?? "");
        setSubmitted(true);
      } else {
        setSubmitted(false);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "دریافت اطلاعات اتاق فعلی ناموفق بود.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;

    const fetchCurrentRoom = async () => {
      try {
        const response = await currentRoomApi.currentRoom();
        if (cancelled) return;

        setData(response);
        setError(null);

        const existing = response.myRoomReview;
        if (existing && typeof existing === "object") {
          setRoomRating(Number(existing.rating) || 0);
          setRoomComment(existing.comment ?? "");
          setSubmitted(true);
        }
      } catch (err) {
        if (cancelled) return;
        setError(
          err instanceof Error
            ? err.message
            : "دریافت اطلاعات اتاق فعلی ناموفق بود.",
        );
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    void fetchCurrentRoom();
    return () => {
      cancelled = true;
    };
  }, []);

  const refresh = useCallback(() => loadCurrentRoom(), [loadCurrentRoom]);

  /* ---------------------------------------------------------------------- */
  /* داده‌های مشتق                                                          */
  /* ---------------------------------------------------------------------- */

  const currentRoom: CurrentRoomInfo = useMemo(() => {
    if (!data?.currentRoom || !data.myBed) return EMPTY_ROOM;

    const cr = data.currentRoom;
    const myBed = data.myBed;
    const stay = data.stay;

    const bedNumber = myBed.number || myBed.bedNumber || "";
    const bedLabel =
      myBed.label || (bedNumber ? `تخت ${bedNumber}` : "");

    return {
      roomId: cr.roomId,
      roomNumber: cr.roomNumber ?? "",
      building: cr.buildingName ?? "",
      floor: cr.floorLabel || (cr.floor != null ? `طبقه ${cr.floor}` : ""),
      side: cr.side ?? "",
      campus: cr.campus ?? "",
      ownBed: bedLabel || bedNumber,
      ownBedLabel: bedLabel,
      ownBedNote: myBed.description || myBed.status || "",
      staySince: 
        stay?.started_on || myBed.startDate || data.reservation?.start_date ||"",
      
      stayDays: stay?.days ?? 0,
      averageRating: resolveAverageRating(data),
      ratingCount: resolveRatingCount(data),
      capacity: cr.capacity ?? 0,
      area: cr.area ?? 0,
      occupiedBeds: cr.occupiedBeds ?? 0,
      availableBeds: cr.availableBeds ?? 0,
      description: cr.description ?? "",
      facilities: Array.isArray(cr.facilities) ? cr.facilities : [],
      amenities: Array.isArray(cr.amenities) ? cr.amenities : [],
      accommodationRules: Array.isArray(cr.accommodationRules)
        ? cr.accommodationRules
        : [],
    };
  }, [data]);

  const roommates: Roommate[] = useMemo(() => {
    if (!data?.roommates || !Array.isArray(data.roommates)) return [];
    return data.roommates.map(mapRoommate);
  }, [data]);

  const receivedReviews: ReceivedReview[] = useMemo(() => {
    if (!data?.receivedReviews || !Array.isArray(data.receivedReviews)) {
      return [];
    }
    return data.receivedReviews.map(mapReceivedReview);
  }, [data]);

  const myRoomReview: MyRoomReview = useMemo(() => {
    if (!data?.myRoomReview || typeof data.myRoomReview !== "object") {
      return null;
    }
    return data.myRoomReview;
  }, [data]);

  const quickAccess: QuickAccess = useMemo(
    () => data?.quickAccess ?? {},
    [data],
  );

const selectedBed: RoommateBed | null = useMemo(() => {
  if (!dialog || !("roommate" in dialog)) return null;
  return roommateToBed(dialog.roommate);
}, [dialog]);
  const stats = useMemo(
    () => ({
      totalRoommates: roommates.length,
      averageCompatibility:
        roommates.length > 0
          ? Math.round(
              roommates.reduce((sum, r) => sum + r.compatibility, 0) /
                roommates.length,
            )
          : 0,
      averageReviewScore:
        roommates.length > 0
          ? Math.round(
              (roommates.reduce((sum, r) => sum + r.reviewScore, 0) /
                roommates.length) *
                10,
            ) / 10
          : 0,
    }),
    [roommates],
  );

  /* ---------------------------------------------------------------------- */
  /* Actions                                                                */
  /* ---------------------------------------------------------------------- */

  const reviewsForRoommate = useCallback(
    (roommateId: number): RoommateReview[] => {
      const roommate = roommates.find((r) => r.id === roommateId);
      return roommate?.reviews ?? [];
    },
    [roommates],
  );

  const submitRoommateReview = useCallback(
    async (roommate: Roommate, rating: number, comment: string) => {
      const trimmed = comment.trim();
      if (!rating || rating < 1 || rating > 5) {
        setError("لطفاً امتیاز بین ۱ تا ۵ انتخاب کنید.");
        return false;
      }
      if (!trimmed) {
        setError("متن نظر الزامی است.");
        return false;
      }
      if (trimmed.length > 2000) {
        setError("متن نظر نباید بیشتر از ۲۰۰۰ کاراکتر باشد.");
        return false;
      }

      setSaving(true);
      setError(null);

      try {
        const result = await currentRoomApi.createStudentReview({
          targetStudentId: roommate.userId,
          rating: Math.round(rating),
          comment: trimmed,
        });

        notify(
          result.message ||
            "نظر شما ثبت شد و پس از بررسی مدیر منتشر خواهد شد.",
        );
        return true;
      } catch (err) {
        const message =
          err instanceof Error
            ? err.message
            : "ثبت نظر برای هم‌اتاقی ناموفق بود.";
        setError(message);
        notify(message);
        return false;
      } finally {
        setSaving(false);
      }
    },
    [notify],
  );

  const submitRoomReview = useCallback(async () => {
    const trimmed = roomComment.trim();

    if (!roomRating || roomRating < 1 || roomRating > 5) {
      setError("لطفاً ابتدا امتیاز اتاق را انتخاب کنید.");
      return false;
    }
    if (!trimmed) {
      setError("متن نظر الزامی است.");
      return false;
    }
    if (trimmed.length > 2000) {
      setError("متن نظر نباید بیشتر از ۲۰۰۰ کاراکتر باشد.");
      return false;
    }

    setSaving(true);
    setError(null);

    try {
      const result = await currentRoomApi.createRoomReview({
        rating: Math.round(roomRating),
        comment: trimmed,
      });

      setSubmitted(true);
      notify(
        result.message ||
          "نظر شما ثبت شد و پس از بررسی مدیر منتشر خواهد شد.",
      );

      // بعد از ثبت، داده را تازه کن تا myRoomReview به‌روز شود
      try {
        const fresh = await currentRoomApi.currentRoom();
        setData(fresh);
      } catch {
        // نادیده؛ UI از قبل submitted شده
      }

      return true;
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "ثبت امتیاز اتاق ناموفق بود.";
      setError(message);
      notify(message);
      return false;
    } finally {
      setSaving(false);
    }
  }, [roomRating, roomComment, notify]);

  return {
    // داده خام / مشتق
    data,
    currentRoom,
    roommates,
    receivedReviews,
    myRoomReview,
    quickAccess,
    stats,

    // وضعیت
    loading,
    saving,
    error,
    refresh,

    // دیالوگ
    dialog,
    setDialog,
    selectedBed,

    // نظرات هم‌اتاقی
    reviewsForRoommate,
    submitRoommateReview,

    // فرم امتیاز اتاق
    roomRating,
    setRoomRating,
    roomComment,
    setRoomComment,
    submitted,
    setSubmitted,
    submitRoomReview,

    // اعلان
    toast,
    notify,
  };
}
