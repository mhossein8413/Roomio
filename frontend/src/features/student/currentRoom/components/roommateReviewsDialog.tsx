"use client";

import { Star, MessageCircle } from "lucide-react";
import type { Roommate, RoommateReview } from "../types/types";
import { toPersianNumber } from "../../rooms/utils/room.utils";
import Image from "next/image";

const PLACEHOLDER_AVATAR =
  "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='80' height='80' viewBox='0 0 80 80'%3E%3Crect fill='%23e8eef2' width='80' height='80'/%3E%3Ccircle cx='40' cy='32' r='14' fill='%23b0c0c8'/%3E%3Cellipse cx='40' cy='62' rx='22' ry='16' fill='%23b0c0c8'/%3E%3C/svg%3E";

export function RoommateReviewsDialog({
  roommate,
  reviews,
}: {
  roommate: Roommate;
  reviews: RoommateReview[];
}) {
  return (
    <>
<div className="mb-4 flex items-center gap-2.5">
  <div className="relative h-[48px] w-[48px] shrink-0 overflow-hidden rounded-[12px]">
    <Image
      src={roommate.photo || PLACEHOLDER_AVATAR}
      alt={roommate.name}
      fill
      unoptimized
      sizes="48px"
      className="object-cover"
      onError={(e) => {
        (e.currentTarget as HTMLImageElement).src = PLACEHOLDER_AVATAR;
      }}
    />
  </div>
  <div className="flex-1">
    <h2 id="room-dialog-title" className="m-0 text-[15px]">
      نظرات درباره {roommate.name}
    </h2>
    <p className="m-0 text-[8px] text-[var(--muted)]">
      {[roommate.major, roommate.bed].filter(Boolean).join(" · ")}
    </p>
  </div>
  {roommate.reviewScore > 0 && (
    <span className="flex items-center gap-1 rounded-md bg-[color-mix(in_srgb,#c9a65c_14%,transparent)] px-2 py-1 text-[10px] font-bold text-[#b18e48]">
      {toPersianNumber(roommate.reviewScore)}{" "}
      <Star size={12} className="fill-current" />
    </span>
  )}
</div>

      {reviews.length === 0 ? (
        <div className="grid place-items-center gap-2 rounded-[12px] bg-[var(--surface-2)] p-6 text-center">
          <MessageCircle size={28} className="text-[var(--muted)]" />
          <p className="m-0 text-[10px] text-[var(--muted)]">
            هنوز نظر منتشرشده‌ای درباره این هم‌اتاقی وجود ندارد.
          </p>
        </div>
      ) : (
        <div className="grid gap-2.5">
          {reviews.map((r) => (
            <article
              key={String(r.id)}
              className="rounded-[12px] border border-border bg-(--surface) p-3"
            >
<div className="mb-2 flex items-center gap-2">
  <div className="relative h-7 w-7 shrink-0 overflow-hidden rounded-[8px]">
    <Image
      src={r.authorPhoto || PLACEHOLDER_AVATAR}
      alt={r.author}
      fill
      sizes="28px"
      className="object-cover"
      onError={(e) => {
        (e.currentTarget as HTMLImageElement).src = PLACEHOLDER_AVATAR;
      }}
    />
  </div>
  <div className="flex-1">
    <strong className="block text-[9px]">{r.author}</strong>
    {r.date ? (
      <small className="text-[7px] text-(--muted)">
        {r.date}
      </small>
    ) : null}
  </div>
  <span className="flex items-center gap-0.5 text-[9px] font-bold text-[#b18e48]">
    {toPersianNumber(r.rating)}{" "}
    <Star size={11} className="fill-current" />
  </span>
</div>
              <p className="m-0 rounded-[8px] bg-(--surface-2) p-2.5 text-[9px] leading-[2] text-(--text-2)">
                {r.text}
              </p>
            </article>
          ))}
        </div>
      )}
    </>
  );
}
