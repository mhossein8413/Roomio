"use client";

import { Star, Check } from "lucide-react";
import { toPersianNumber } from "../../rooms/utils/room.utils";

export function RoomRatingCard({
  rating,
  setRating,
  comment,
  setComment,
  submitted,
  setSubmitted,
  onSubmit,
  saving = false,
  reviewStatus,
}: {
  rating: number;
  setRating: (n: number) => void;
  comment: string;
  setComment: (s: string) => void;
  submitted: boolean;
  setSubmitted: (b: boolean) => void;
  onSubmit: () => void;
  saving?: boolean;
  reviewStatus?: string;
}) {
  const statusNote =
    reviewStatus === "pending"
      ? "نظر شما در انتظار بررسی مدیر است و هنوز منتشر نشده."
      : reviewStatus === "published"
        ? "نظر شما منتشر شده است."
        : reviewStatus === "hidden"
          ? "نظر شما توسط مدیر مخفی شده است."
          : "نظر شما برای بهبود تجربه اقامت دانشجویان استفاده خواهد شد.";

  return (
    <section
      id="room-rating"
      className="scroll-mt-24 rounded-[13px] border border-[var(--border)] bg-[var(--surface)] p-5 text-center shadow-[var(--shadow)]"
    >
      <span className="mx-auto mb-[11px] grid h-[42px] w-[42px] place-items-center rounded-[12px] bg-[color-mix(in_srgb,#c9a65c_13%,transparent)] text-[#b38e41]">
        <Star size={22} />
      </span>
      <h2 className="mb-1.5 text-[13px]">
        {submitted ? "از ثبت نظر شما ممنونیم" : "تجربه‌ات از این اتاق چطوره؟"}
      </h2>
      <p className="mb-3 text-[8px] leading-[1.8] text-[var(--muted)]">
        {submitted
          ? statusNote
          : "امتیاز و نظر شما به انتخاب بهتر دانشجویان آینده کمک می‌کند."}
      </p>

      {submitted ? (
        <div className="grid min-h-[108px] place-items-center content-center gap-1.5 text-[var(--success)]">
          <Check size={22} />
          <strong className="text-[12px] text-[var(--text)]">
            {toPersianNumber(rating)} از ۵
          </strong>
          {comment ? (
            <p className="max-w-[260px] text-[8px] leading-[1.8] text-[var(--text-2)]">
              {comment}
            </p>
          ) : null}
          {/* طبق API هر رزرو فقط یک نظر اتاق دارد؛ ویرایش محلی فقط برای نمایش فرم است و دوباره ثبت نمی‌شود مگر بک‌اند اجازه دهد */}
          <button
            type="button"
            onClick={() => setSubmitted(false)}
            className="border-0 bg-transparent text-[8px] text-[var(--primary)]"
          >
            مشاهده / ویرایش متن
          </button>
        </div>
      ) : (
        <>
          <div className="my-[9px] mb-3 flex justify-center gap-0.5 [direction:ltr]">
            {[1, 2, 3, 4, 5].map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => setRating(s)}
                aria-label={`${toPersianNumber(s)} ستاره`}
                aria-pressed={s === rating}
                disabled={saving}
                className={`p-0.5 ${s <= rating ? "text-[#c9a65c]" : "text-[var(--border)]"}`}
              >
                <Star size={22} className={s <= rating ? "fill-current" : ""} />
              </button>
            ))}
          </div>
          <textarea
            value={comment}
            onChange={(e) => setComment(e.target.value.slice(0, 2000))}
            placeholder="نظرت رو درباره نور، آرامش، امکانات و فضای اتاق بنویس..."
            maxLength={2000}
            disabled={saving}
            className="min-h-[66px] w-full resize-y rounded-[9px] border border-[var(--border)] bg-[var(--surface-2)] p-[9px] text-[8px] leading-[1.8] text-[var(--text)] focus:border-[var(--focus)] focus:outline focus:outline-[3px] focus:outline-[color-mix(in_srgb,var(--focus)_14%,transparent)]"
          />
          <button
            type="button"
            disabled={!rating || !comment.trim() || saving}
            onClick={onSubmit}
            className="mt-2 flex h-[35px] w-full items-center justify-center gap-2 rounded-[10px] bg-[var(--primary)] text-[9px] text-white disabled:cursor-not-allowed disabled:opacity-50"
          >
            {saving ? "در حال ثبت..." : "ثبت امتیاز و نظر"}{" "}
            {!saving && <Check size={16} />}
          </button>
        </>
      )}
    </section>
  );
}
