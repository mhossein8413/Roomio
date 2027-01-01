"use client";

import { useState } from "react";
import {
  Star,
  User,
  DoorOpen,
  ChevronDown,
  ChevronUp,
  MessageCircle,
} from "lucide-react";
import Image from "next/image";

import type { ReceivedReview } from "../types/types";
import { toPersianNumber } from "../../rooms/utils/room.utils";

const PLACEHOLDER_AVATAR =
  "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='80' height='80' viewBox='0 0 80 80'%3E%3Crect fill='%23e8eef2' width='80' height='80'/%3E%3Ccircle cx='40' cy='32' r='14' fill='%23b0c0c8'/%3E%3Cellipse cx='40' cy='62' rx='22' ry='16' fill='%23b0c0c8'/%3E%3C/svg%3E";

export function ReviewsReceived({
  reviews,
}: {
  reviews: ReceivedReview[];
}) {
  const [showAll, setShowAll] = useState(false);

  const visible = showAll ? reviews : reviews.slice(0, 2);

  return (
    <section className="mt-6 w-full">
      {/* Header */}
      <div className="mb-4">
        <h2 className="mb-1 text-base font-bold text-foreground">
          نظرات دریافتی
        </h2>

        <p className="m-0 text-xs leading-6 text-(--muted)">
          بازخوردهایی که درباره شما یا اتاقتان ثبت و منتشر شده‌اند.
        </p>
      </div>

      {/* Empty state */}
      {reviews.length === 0 ? (
        <div className="flex min-h-44 flex-col items-center justify-center gap-3 rounded-xl border border-border bg-card p-6 text-center shadow-(--shadow)">
          <div className="flex h-12 w-12 items-center justify-center rounded-full bg-(--primary-soft)">
            <MessageCircle
              size={24}
              className="text-primary"
            />
          </div>

          <p className="m-0 text-sm text-(--muted)">
            هنوز نظر منتشرشده‌ای برای نمایش وجود ندارد.
          </p>
        </div>
      ) : (
        <>
          {/* Reviews Grid */}
          <div className="grid grid-cols-2 gap-4 max-[720px]:grid-cols-1">
            {visible.map((r) => (
              <article
                key={String(r.id)}
                className="
                  flex min-w-0 flex-col
                  rounded-xl border border-border
                  bg-card p-4
                  shadow-(--shadow)
                  transition-shadow duration-200
                  hover:shadow-md
                "
              >
                {/* Review Header */}
                <div className="flex items-center gap-3">
                  {/* Review Type Icon */}
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-(--primary-soft) text-primary">
                    {r.type === "about-me" ? (
                      <User size={19} />
                    ) : (
                      <DoorOpen size={19} />
                    )}
                  </div>

                  {/* Title */}
                  <div className="min-w-0 flex-1">
                    <strong className="block truncate text-sm font-bold text-foreground">
                      {r.title}
                    </strong>

                    {r.subtitle && (
                      <small className="mt-1 block truncate text-xs text-(--muted)">
                        {r.subtitle}
                      </small>
                    )}
                  </div>

                  {/* Rating */}
                  <div className="flex shrink-0 items-center gap-1 rounded-lg bg-amber-500/10 px-2 py-1">
                    <span className="text-xs font-bold text-amber-600">
                      {toPersianNumber(r.rating)}
                    </span>

                    <Star
                      size={14}
                      className="fill-amber-500 text-amber-500"
                    />
                  </div>
                </div>

                {/* Review Text */}
                <blockquote
                  className="
                    my-4 min-h-20
                    rounded-lg
                    bg-(--surface-2)
                    p-3
                    text-sm leading-7
                    text-(--text-2)
                    break-words
                  "
                >
                  {r.text}
                </blockquote>

                {/* Author */}
                <div className="mt-auto flex items-center gap-3 border-t border-border pt-3">
                  {/* Author Avatar */}
                  <div className="relative h-10 w-10 shrink-0 overflow-hidden rounded-full bg-muted">
                    <Image
                      src={r.authorPhoto || PLACEHOLDER_AVATAR}
                      alt={r.author || "تصویر کاربر"}
                      width={40}
                      height={40}
                      unoptimized
                      className="block h-full w-full object-cover"
                      onError={(e) => {
                        const img = e.currentTarget;

                        if (img.dataset.fallback !== "true") {
                          img.dataset.fallback = "true";
                          img.src = PLACEHOLDER_AVATAR;
                        }
                      }}
                    />
                  </div>

                  {/* Author Info */}
                  <div className="min-w-0 flex-1">
                    <strong className="block truncate text-xs font-bold text-foreground">
                      {r.author || "کاربر"}
                    </strong>

                    {r.authorNote && (
                      <small className="mt-1 block truncate text-[11px] text-(--muted)">
                        {r.authorNote}
                      </small>
                    )}
                  </div>
                </div>
              </article>
            ))}
          </div>

          {/* Show More / Less */}
          {reviews.length > 2 && (
            <div className="mt-5 flex justify-center">
              <button
                type="button"
                onClick={() => setShowAll((prev) => !prev)}
                className="
                  flex items-center justify-center gap-2
                  rounded-xl border border-border
                  bg-card px-5 py-2.5
                  text-xs font-semibold text-primary
                  transition-colors duration-200
                  hover:bg-(--primary-soft)
                "
              >
                {showAll ? (
                  <>
                    <ChevronUp size={16} />
                    نمایش کمتر
                  </>
                ) : (
                  <>
                    <ChevronDown size={16} />
                    مشاهده بیشتر
                    ({toPersianNumber(reviews.length - 2)} نظر دیگر)
                  </>
                )}
              </button>
            </div>
          )}
        </>
      )}
    </section>
  );
}