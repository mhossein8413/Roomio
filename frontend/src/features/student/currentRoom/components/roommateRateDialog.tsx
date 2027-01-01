"use client";

import { useState } from "react";
import { Star, Check } from "lucide-react";
import type { Roommate } from "../types/types";
import { toPersianNumber } from "../../rooms/utils/room.utils";

export function RoommateRateDialog({
  roommate,
  onSubmit,
  saving = false,
}: {
  roommate: Roommate;
  onSubmit: (rating: number, comment: string) => Promise<boolean>;
  saving?: boolean;
}) {
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const busy = saving || submitting;

  const handleSubmit = async () => {
    if (!comment.trim() || busy) return;
    setSubmitting(true);
    try {
      await onSubmit(rating, comment.trim());
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      <div className="mx-auto mb-3 grid h-11 w-11 place-items-center rounded-[12px] bg-[color-mix(in_srgb,#c9a65c_13%,transparent)] text-[#b38e41]">
        <Star size={23} />
      </div>
      <h2 id="room-dialog-title" className="mb-1.5 text-center text-[16px]">
        ثبت نظر برای {roommate.name}
      </h2>
      <p className="mx-auto mb-4 max-w-[340px] text-center text-[9px] leading-[1.9] text-[var(--muted)]">
        تجربه هم‌اتاقی بودن خود را صادقانه و محترمانه ثبت کنید. نظر پس از بررسی
        مدیر منتشر می‌شود.
      </p>

      <div className="my-2 flex justify-center gap-0.5 [direction:ltr]">
        {[1, 2, 3, 4, 5].map((s) => (
          <button
            key={s}
            type="button"
            onClick={() => setRating(s)}
            disabled={busy}
            aria-label={`${toPersianNumber(s)} ستاره`}
            className={`p-0.5 ${s <= rating ? "text-[#c9a65c]" : "text-[var(--border)]"}`}
          >
            <Star size={22} className={s <= rating ? "fill-current" : ""} />
          </button>
        ))}
      </div>

      <label className="mt-3 block text-[9px] font-semibold text-[var(--text-2)]">
        نظر شما
        <textarea
          value={comment}
          onChange={(e) => setComment(e.target.value.slice(0, 2000))}
          placeholder="مثلاً در رعایت سکوت و نظافت فضای مشترک..."
          maxLength={2000}
          disabled={busy}
          className="mt-1.5 min-h-[95px] w-full resize-y rounded-[9px] border border-[var(--border)] bg-[var(--surface-2)] p-2.5 text-[9px] font-normal leading-[1.8] text-[var(--text)]"
        />
      </label>

      <button
        type="button"
        disabled={!comment.trim() || busy}
        onClick={() => void handleSubmit()}
        className="mt-2.5 flex w-full items-center justify-center gap-2 rounded-[10px] bg-[var(--primary)] py-3 text-[10px] text-white disabled:cursor-not-allowed disabled:opacity-50"
      >
        {busy ? "در حال ثبت..." : "ثبت امتیاز و نظر"}{" "}
        {!busy && <Check size={16} />}
      </button>
    </>
  );
}
