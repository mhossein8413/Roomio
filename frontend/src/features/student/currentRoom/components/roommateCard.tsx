"use client";

import { User, MessageCircle, Star } from "lucide-react";
import type { Roommate, CurrentDialog } from "../types/types";
import { toPersianNumber } from "../../rooms/utils/room.utils";
import Image from "next/image";

const PLACEHOLDER_AVATAR =
  "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='80' height='80' viewBox='0 0 80 80'%3E%3Crect fill='%23e8eef2' width='80' height='80'/%3E%3Ccircle cx='40' cy='32' r='14' fill='%23b0c0c8'/%3E%3Cellipse cx='40' cy='62' rx='22' ry='16' fill='%23b0c0c8'/%3E%3C/svg%3E";

export function RoommateCard({
  roommate,
  open,
}: {
  roommate: Roommate;
  open: (dialog: CurrentDialog) => void;
}) {
  const onlineLabel =
    roommate.online === true
      ? "آنلاین"
      : roommate.online === false
        ? "آفلاین"
        : "وضعیت نامشخص";

  return (
    <article className="relative rounded-[13px] border border-border bg-card p-3.75 shadow-(--shadow)">
      <div className="flex items-center gap-2.5">
<div className="relative shrink-0">
  <div className="relative h-11.5 w-11.5 overflow-hidden rounded-xl">
    <Image
      src={roommate.photo || PLACEHOLDER_AVATAR}
      alt={roommate.name}
      fill
      unoptimized
      sizes="46px"
      className="object-cover"
      onError={(e) => {
        (e.currentTarget as HTMLImageElement).src = PLACEHOLDER_AVATAR;
      }}
    />
  </div>
  {roommate.online !== null && (
    <i
      className={`absolute -left-px bottom-px h-2.25 w-2.25 rounded-full border-2 border-card ${
        roommate.online
          ? "bg-(--success)"
          : "bg-(--neutral,#94a3a0)"
      }`}
    />
  )}
</div>
        <div>
          <h3 className="mb-0.75 text-[11px]">{roommate.name}</h3>
          <p className="mb-0.75 text-[8px] text-(--text-2)">
            {[roommate.major, roommate.year].filter(Boolean).join(" · ") ||
              "—"}
          </p>
          <span className="text-[7px] text-(--muted)">
            {[roommate.bed, onlineLabel].filter(Boolean).join(" · ")}
          </span>
        </div>
      </div>

      {roommate.compatibility > 0 && (
        <div className="absolute left-3.75 top-3.75 text-left">
          <b className="block text-3.75 text-primary)">
            {toPersianNumber(roommate.compatibility)}٪
          </b>
          <span className="block text-[7px] text-(--muted)">هماهنگی</span>
        </div>
      )}

      {roommate.traits.length > 0 && (
        <div className="my-[13px] flex flex-wrap gap-[5px]">
          {roommate.traits.map((t) => (
            <span
              key={t}
              className="rounded-md bg-(--surface-2) px-[7px] py-1 text-[7px] text-(--text-2)"
            >
              {t}
            </span>
          ))}
        </div>
      )}

      <div className="flex gap-[5px] border-t border-border) pt-[11px]">
        <button
          type="button"
          onClick={() => open({ type: "profile", roommate })}
          className="flex min-h-[29px] flex-1 items-center justify-center gap-1 rounded-lg border border-border bg-card px-1 text-[7px] text-(--text-2) hover:border-primary hover:bg-(--primary-soft) hover:text-primary"
        >
          <User size={15} /> مشاهده پروفایل
        </button>
        <button
          type="button"
          onClick={() => open({ type: "roommate-reviews", roommate })}
          className="flex min-h-[29px] flex-1 items-center justify-center gap-1 rounded-lg border border-border bg-card px-1 text-[7px] text-(--text-2) hover:border-primary hover:bg-(--primary-soft) hover:text-primary"
        >
          <MessageCircle size={15} /> نظرات
        </button>
        <button
          type="button"
          onClick={() => open({ type: "rate-roommate", roommate })}
          className="flex min-h-[29px] flex-1 items-center justify-center gap-1 rounded-lg border border-border bg-card px-1 text-[7px] text-(--text-2) hover:border-primary hover:bg-(--primary-soft) hover:text-primary"
        >
          <Star size={15} /> ثبت نظر
        </button>
      </div>
    </article>
  );
}
