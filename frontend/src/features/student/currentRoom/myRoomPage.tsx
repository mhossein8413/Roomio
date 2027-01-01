"use client";

import { useState } from "react";
import { Check, AlertCircle, RefreshCw } from "lucide-react";

import { RoomFacts } from "./components/roomFact";
import { RoomAbout } from "./components/roomAbout";
import { RoomDialog } from "../rooms/detail/components/roomDialog";

import { MyRoomHero } from "./components/myRoomHero";
import { QuickActions } from "./components/quickActions";
import { RoommatesSection } from "./components/roommatesSection";
import { RoomRatingCard } from "./components/roomRatingCard";
import { ReviewsReceived } from "./components/reviewsReceived";
import { RoommateReviewsDialog } from "./components/roommateReviewsDialog";
import { RoommateRateDialog } from "./components/roommateRateDialog";
import { RoommateProfileDialog } from "./components/roommateProfileDialog";
import { MyBedCard } from "./components/myBedCrad";

import { useMyRoom } from "./hooks/useMyRoom";
import type { RoomDetailTab } from "../rooms/detail/types/types";

export default function MyRoomPage() {
  const room = useMyRoom();
  const [tab, setTab] = useState<RoomDetailTab>("overview");

  const isProfile = room.dialog?.type === "profile";
  const isRoommateReviews = room.dialog?.type === "roommate-reviews";
  const isRateRoommate = room.dialog?.type === "rate-roommate";

  const roommateFromDialog =
    room.dialog && "roommate" in room.dialog ? room.dialog.roommate : null;

  if (room.loading) {
    return (
      <main className="grid min-h-64 place-items-center px-4">
        <p className="text-sm text-muted-foreground">
          در حال دریافت اطلاعات اتاق فعلی...
        </p>
      </main>
    );
  }

  if (room.error && !room.data) {
    return (
      <main className="mx-auto flex min-h-64 max-w-md flex-col items-center justify-center gap-3 px-4 text-center">
        <AlertCircle className="text-(--danger,#b42318)" size={28} />
        <p className="text-sm text-(--text)">{room.error}</p>
        <button
          type="button"
          onClick={() => void room.refresh()}
          className="flex items-center gap-2 rounded-[10px] bg-(--primary) px-4 py-2 text-[10px] text-white"
        >
          <RefreshCw size={14} /> تلاش دوباره
        </button>
      </main>
    );
  }

  // meta و config برای کامپوننت‌های مشترک room detail از داده واقعی ساخته می‌شوند
  const roomMeta = {
    number: room.currentRoom.roomNumber,
    building: room.currentRoom.building,
    floor: room.currentRoom.floor,
    side: room.currentRoom.side || "",
    genderLabel: "",
    campus: room.currentRoom.campus || "",
    rating: room.currentRoom.averageRating,
    ratingCount: room.currentRoom.ratingCount,
    updatedAt: "",
  };

  const config = {
    id: "from-api",
    capacity: room.currentRoom.capacity,
    area: room.currentRoom.area,
    label:
      room.currentRoom.capacity > 0
        ? `${room.currentRoom.capacity} نفره`
        : "",
  };

  return (
    <div className="mx-auto max-w-[1370px] px-4 pt-[25px] max-[500px]:px-3.5">
      <MyRoomHero info={room.currentRoom} />

      <div className="mt-[18px] grid grid-cols-[minmax(0,1fr)_275px] items-stretch gap-[18px] max-[1120px]:grid-cols-1">
        <MyBedCard info={room.currentRoom} roommates={room.roommates} />
        <QuickActions info={room.currentRoom} quickAccess={room.quickAccess} />
      </div>

      <RoommatesSection roommates={room.roommates} open={room.setDialog} />

      <div className="mt-[18px]">
        <RoomFacts config={config} meta={roomMeta} />
      </div>

      <div className="mt-[22px] grid grid-cols-[minmax(0,1.45fr)_minmax(280px,0.75fr)] items-stretch gap-[18px] max-[1120px]:grid-cols-1">
        <RoomAbout tab={tab} setTab={setTab} info={room.currentRoom} />
        <RoomRatingCard
          rating={room.roomRating}
          setRating={room.setRoomRating}
          comment={room.roomComment}
          setComment={room.setRoomComment}
          submitted={room.submitted}
          setSubmitted={room.setSubmitted}
          saving={room.saving}
          reviewStatus={room.myRoomReview?.status}
          onSubmit={() => {
            void room.submitRoomReview();
          }}
        />
      </div>

      <ReviewsReceived reviews={room.receivedReviews} />

      <footer className="flex items-center justify-between px-0.5 py-[22px] text-[8px] text-[var(--muted)] max-[500px]:flex-col max-[500px]:items-start max-[500px]:gap-2">
        <span>© ۱۴۰۵ Roomio</span>
        <span>مرکز پشتیبانی · قوانین استفاده · حریم خصوصی</span>
      </footer>

      <RoomDialog
        open={room.dialog !== null}
        drawer={isProfile}
        onClose={() => room.setDialog(null)}
      >
        {isProfile && roommateFromDialog && (
          <RoommateProfileDialog
            roommate={roommateFromDialog}
            reviews={room.reviewsForRoommate(roommateFromDialog.id)}
          />
        )}
        {isRoommateReviews && roommateFromDialog && (
          <RoommateReviewsDialog
            roommate={roommateFromDialog}
            reviews={room.reviewsForRoommate(roommateFromDialog.id)}
          />
        )}
        {isRateRoommate && roommateFromDialog && (
          <RoommateRateDialog
            roommate={roommateFromDialog}
            saving={room.saving}
            onSubmit={async (rating, comment) => {
              const ok = await room.submitRoommateReview(
                roommateFromDialog,
                rating,
                comment,
              );
              return ok;
            }}
          />
        )}
      </RoomDialog>

      {room.toast && (
        <div
          role="status"
          className="fixed bottom-6 left-6 z-[110] flex min-h-[42px] max-w-[min(360px,calc(100vw-2rem))] animate-[toast-in_0.2s_ease] items-center gap-[7px] rounded-[10px] border border-[color-mix(in_srgb,var(--success)_25%,var(--border))] bg-[var(--elevated,#fff)] px-3.5 text-[9px] text-[var(--success)] shadow-[0_12px_32px_rgba(3,30,25,0.16)]"
        >
          <Check size={16} className="shrink-0" />
          <span>{room.toast}</span>
        </div>
      )}
    </div>
  );
}
