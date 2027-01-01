"use client";

import { useState } from "react";
import { User, Clock, Star, ArrowLeft, MessageCircle } from "lucide-react";
import type { Roommate, RoommateReview } from "../types/types";
import { toPersianNumber } from "../../rooms/utils/room.utils";
import Image from "next/image";

const PLACEHOLDER_AVATAR =
  "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160' viewBox='0 0 160 160'%3E%3Crect fill='%23e8eef2' width='160' height='160'/%3E%3Ccircle cx='80' cy='64' r='28' fill='%23b0c0c8'/%3E%3Cellipse cx='80' cy='124' rx='44' ry='32' fill='%23b0c0c8'/%3E%3C/svg%3E";

export function RoommateProfileDialog({
  roommate,
  reviews,
}: {
  roommate: Roommate;
  reviews: RoommateReview[];
}) {
  const [fullProfile, setFullProfile] = useState(false);

  const lifestyleRows: Array<[string, string]> = [
    ["برنامه خواب", roommate.lifestyle.sleep],
    ["نظافت", roommate.lifestyle.cleanliness],
    ["محیط مطالعه", roommate.lifestyle.study],
    ["ارتباط اجتماعی", roommate.lifestyle.social],
  ].filter(([, value]) => Boolean(value && value.trim())) as Array<
    [string, string]
  >;

  const topReview = reviews[0];
  const hasCompatibility = roommate.compatibility > 0;
  const hasTraits = roommate.traits.length > 0;
  const hasBio = Boolean(roommate.bio && roommate.bio.trim());

  return (
    <div className="mx-3 mb-2">
<div className="relative mx-auto mt-1 mb-3.5 h-[83px] w-[83px] overflow-hidden rounded-[24px] border-4 border-[var(--surface)] shadow-[0_0_0_1px_var(--border),0_8px_18px_#213f4712]">
  <Image
    src={roommate.photo || PLACEHOLDER_AVATAR}
    alt={roommate.name}
    fill
    unoptimized
    sizes="83px"
    className="object-cover"
    onError={(e) => {
      (e.currentTarget as HTMLImageElement).src = PLACEHOLDER_AVATAR;
    }}
  />
</div>

      <span className="block text-center text-[9px] text-(--muted)">
        {[roommate.bed, roommate.year].filter(Boolean).join(" · ") ||
          "هم‌اتاقی فعلی"}
      </span>

      <h2 id="room-dialog-title" className="my-1.5 text-center text-[20px]">
        {roommate.name}
      </h2>

      <p className="mb-5 text-center text-[11px] text-(--text-2)">
        {[roommate.major, roommate.year].filter(Boolean).join(" · ") || "—"}
      </p>

      {hasCompatibility ? (
        <div className="flex items-center justify-between rounded-[12px] border border-border bg-(--surface-2) p-[13px] text-right">
          <span className="text-[11px]">
            هماهنگی سبک زندگی
            {roommate.compatibilityReason ? (
              <small className="mt-1 block max-w-[220px] text-[8px] leading-[1.7] text-(--muted)]">
                {roommate.compatibilityReason}
              </small>
            ) : (
              <small className="mt-1 block text-[8px] text-(--muted)">
                بر اساس تطبیق پروفایل
              </small>
            )}
          </span>
          <strong className="text-[24px] text-primary">
            {toPersianNumber(roommate.compatibility)}٪
          </strong>
        </div>
      ) : null}

      {hasTraits ? (
        <div className="my-4 flex flex-wrap justify-center gap-1.5">
          {roommate.traits.map((t) => (
            <span
              key={t}
              className="rounded-[7px] bg-(--primary-soft) px-2.5 py-[5px] text-[9px] text-primary"
            >
              {t}
            </span>
          ))}
        </div>
      ) : (
        <div className="my-4" />
      )}

      <section className="mt-[18px] rounded-[12px] border border-border p-[15px] text-right">
        <h3 className="mb-2.5 flex items-center gap-1.5 text-[11px] text-(--text)">
          <User size={15} className="text-primary)" /> کمی درباره من
        </h3>
        <p className="m-0 mb-[18px] text-[10px] leading-[2] text-(--text-2)">
          {hasBio
            ? roommate.bio
            : "توضیحی از سمت این دانشجو ثبت نشده است."}
        </p>

        <h3 className="mb-2.5 flex items-center gap-1.5 text-[11px] text-(--text)">
          <Clock size={15} className="text-primary" /> سبک زندگی و
          عادت‌ها
        </h3>
        {lifestyleRows.length === 0 ? (
          <p className="m-0 mb-[18px] text-[9px] text-(--muted)">
            اطلاعات سبک زندگی ثبت نشده است.
          </p>
        ) : (
          <dl className="m-0 mb-[18px]">
            {lifestyleRows.map(([dt, dd]) => (
              <div
                key={dt}
                className="flex justify-between gap-2 border-b border-border py-2 text-[9px]"
              >
                <dt className="text-(--muted)">{dt}</dt>
                <dd className="m-0 text-left text-(--text-2)">{dd}</dd>
              </div>
            ))}
          </dl>
        )}

        {roommate.reviewScore > 0 || roommate.totalReviews > 0 ? (
          <>
            <h3 className="mb-2.5 flex items-center gap-1.5 text-[11px] text-(--text)">
              <Star size={15} className="text-primary" /> امتیاز
              دریافت‌شده
            </h3>
            <p className="m-0 text-[9px] text-(--text-2)">
              میانگین {toPersianNumber(roommate.reviewScore)} از ۵
              {roommate.totalReviews > 0
                ? ` · ${toPersianNumber(roommate.totalReviews)} نظر`
                : ""}
            </p>
          </>
        ) : null}
      </section>

      {topReview ? (
        <div className="mt-[18px] rounded-[12px] bg-(--surface-2) p-[15px] text-right">
          <h3 className="m-0 flex items-center justify-between text-[11px]">
            نظر منتشرشده
            <span className="text-[10px] text-[#b2915c]">
              {toPersianNumber(topReview.rating)} ★
            </span>
          </h3>
          <p className="text-[11px] leading-[2] text-(--text-2)">
            «{topReview.text}»
          </p>
          <small className="text-[9px] text-(--muted)">
            {[topReview.author, topReview.date].filter(Boolean).join(" · ")}
          </small>
        </div>
      ) : (
        <div className="mt-[18px] grid place-items-center gap-1.5 rounded-[12px] bg-(--surface-2) p-[15px] text-center">
          <MessageCircle size={20} className="text-(--muted)" />
          <p className="m-0 text-[9px] text-(--muted)">
            هنوز نظر منتشرشده‌ای درباره این هم‌اتاقی وجود ندارد.
          </p>
        </div>
      )}

      {fullProfile ? (
        <div className="mt-3 rounded-[12px] border border-border px-[15px] py-3 text-right text-[10px] leading-[2] text-(--text-2)">
          {roommate.bed ? <p className="m-0">تخت: {roommate.bed}</p> : null}
          {roommate.year ? <p className="m-0">{roommate.year}</p> : null}
          {roommate.major ? <p className="m-0">رشته: {roommate.major}</p> : null}
          {hasCompatibility ? (
            <p className="m-0">
              هماهنگی: {toPersianNumber(roommate.compatibility)}٪
            </p>
          ) : null}
          {hasTraits ? (
            <p className="m-0">برچسب‌ها: {roommate.traits.join(" · ")}</p>
          ) : null}
          {lifestyleRows.map(([k, v]) => (
            <p key={k} className="m-0">
              {k}: {v}
            </p>
          ))}
        </div>
      ) : null}

      <button
        type="button"
        onClick={() => setFullProfile((v) => !v)}
        className="mt-3.5 flex w-full items-center justify-center gap-2 rounded-[10px] bg-primary py-3 text-[11px] text-white"
      >
        {fullProfile ? "نمایش خلاصه پروفایل" : "مشاهده پروفایل کامل"}
        <ArrowLeft size={16} />
      </button>
    </div>
  );
}
