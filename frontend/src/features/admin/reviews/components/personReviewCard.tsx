import { Star, Eye, EyeOff, Clock, UserRound } from "lucide-react";

import type { PersonReview } from "../types/review.types";

interface Props {
  review: PersonReview;
  onView: (review: PersonReview) => void;
}

export default function PersonReviewCard({ review, onView }: Props) {
  const statusConfig = {
    published: {
      label: "منتشر شده",
      icon: Eye,
      className: "bg-emerald-500/10 text-emerald-600",
    },
    hidden: {
      label: "مخفی شده",
      icon: EyeOff,
      className: "bg-red-500/10 text-red-500",
    },
    pending: {
      label: "در انتظار بررسی",
      icon: Clock,
      className: "bg-amber-500/10 text-amber-600",
    },
  };

  const status = statusConfig[review.status];
  const StatusIcon = status.icon;

  return (
    <article className="rounded-2xl border border-border bg-card p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex size-11 items-center justify-center rounded-full bg-primary/10 font-bold text-primary">
            {review.studentName.charAt(0)}
          </div>

          <div>
            <h3 className="font-semibold text-foreground">
              {review.studentName}
            </h3>
            <p className="mt-1 text-xs text-muted-foreground">
              {review.studentNumber}
            </p>
          </div>
        </div>

        <span
          className={`flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs ${status.className}`}
        >
          <StatusIcon size={14} />
          {status.label}
        </span>
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-1">
          {Array.from({ length: 5 }).map((_, index) => (
            <Star
              key={index}
              size={16}
              className={
                index < review.rating
                  ? "fill-amber-400 text-amber-400"
                  : "text-muted-foreground/30"
              }
            />
          ))}
          <span className="mr-1 text-sm font-bold text-foreground">
            {review.rating}
          </span>
        </div>

        <span className="flex items-center gap-1 text-xs text-muted-foreground">
          <UserRound size={14} />
          {review.targetStudentName} · {review.targetStudentNumber}
        </span>
      </div>

      <p className="mt-2 line-clamp-2 text-sm leading-7 text-muted-foreground">
        {review.comment}
      </p>

      <div className="mt-4 flex items-center justify-between border-t border-border pt-4">
        <span className="text-xs text-muted-foreground">
          {review.createdAt ? new Intl.DateTimeFormat("fa-IR", { dateStyle: "medium" }).format(new Date(review.createdAt)) : "—"}
        </span>

        <button
          type="button"
          onClick={() => onView(review)}
          className="text-sm font-semibold text-primary hover:underline"
        >
          مشاهده جزئیات
        </button>
      </div>
    </article>
  );
}