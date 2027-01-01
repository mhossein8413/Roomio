
"use client";

import {
  X,
  Star,
  UserRound,
  Building2,
  CalendarDays,
  CheckCircle2,
  EyeOff,
  Clock,
} from "lucide-react";

import type {
  Review,
  ReviewStatus,
} from "../types/review.types";
import Image from "next/image";

interface ReviewDetailsDialogProps {
  review: Review | null;
  onClose: () => void;
  onStatusChange: (
    reviewId: number,
    type: "room" | "person",
    status: ReviewStatus,
    moderationNote?: string
  ) => Promise<boolean>;
  saving?: boolean;
}

export default function ReviewDetailsDialog({
  review,
  onClose,
  onStatusChange,
  saving = false,
}: ReviewDetailsDialogProps) {
  if (!review) return null;

  const statusLabels: Record<ReviewStatus, string> = {
    published: "منتشر شده",
    pending: "در انتظار بررسی",
    hidden: "مخفی شده",
  };

  const statusStyles: Record<ReviewStatus, string> = {
    published: "bg-emerald-500/10 text-emerald-600",
    pending: "bg-amber-500/10 text-amber-600",
    hidden: "bg-red-500/10 text-red-500",
  };

  const formattedDate = new Intl.DateTimeFormat("fa-IR", {
    dateStyle: "long",
  }).format(new Date(review.createdAt || ""));

  return (
    <div
      dir="rtl"
      className="fixed inset-0 z-[100] flex items-center justify-center overflow-y-auto bg-black/50 p-4 backdrop-blur-sm"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
    >
      <div className="my-auto w-full max-w-2xl overflow-hidden rounded-2xl border border-border bg-card shadow-2xl">

        {/* Header */}
        <div className="flex items-center justify-between border-b border-border px-6 py-5">
          <div>
            <h2 className="text-lg font-bold text-foreground">
              جزئیات نظر دانشجو
            </h2>

            <p className="mt-1 text-xs text-muted-foreground">
              مشاهده و مدیریت نظر ثبت شده
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="بستن"
            className="flex size-9 items-center justify-center rounded-lg text-muted-foreground transition hover:bg-card-secondary hover:text-foreground"
          >
            <X size={19} />
          </button>
        </div>

        <div className="max-h-[70vh] space-y-6 overflow-y-auto p-6">

          {/* Student Information */}
          <section className="flex flex-col gap-4 rounded-xl border border-border bg-card-secondary/50 p-4 sm:flex-row sm:items-center">
<div className="flex items-center gap-3">
  {review.avatar ? (
    <div className="relative size-14 shrink-0 overflow-hidden rounded-full">
      <Image
        src={review.avatar}
        alt={review.studentName}
        fill
        unoptimized
        sizes="56px"
        className="object-cover"
      />
    </div>
  ) : (
    <div className="flex size-14 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary">
      <UserRound size={25} />
    </div>
  )}

  <div>
    <h3 className="font-bold text-foreground">
      {review.studentName}
    </h3>

    <p className="mt-1 text-xs text-muted-foreground">
      شماره دانشجویی: {review.studentNumber}
    </p>
  </div>
</div>
            <div className="sm:mr-auto">
              <span
                className={`inline-flex rounded-lg px-3 py-2 text-xs font-medium ${statusStyles[review.status]}`}
              >
                {statusLabels[review.status]}
              </span>
            </div>
          </section>

       {/* Target / Room Information */}
{review.type === "person" ? (
  <>
    <section>
      <h3 className="mb-3 text-sm font-bold text-foreground">
        اطلاعات دانشجوی مورد نظر
      </h3>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <InfoItem
          icon={<UserRound size={17} />}
          label="نام دانشجو"
          value={review.targetStudentName}
        />
        <InfoItem
          icon={<UserRound size={17} />}
          label="شماره دانشجویی"
          value={review.targetStudentNumber}
        />
      </div>
    </section>

    <section>
      <h3 className="mb-3 text-sm font-bold text-foreground">
        اطلاعات اتاق
      </h3>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <InfoItem
          icon={<Building2 size={17} />}
          label="ساختمان"
          value={review.buildingName}
        />
        <InfoItem
          icon={<Building2 size={17} />}
          label="شماره اتاق"
          value={review.roomNumber}
        />
        <InfoItem
          icon={<CalendarDays size={17} />}
          label="تاریخ ثبت نظر"
          value={formattedDate}
        />
        <InfoItem
          icon={<Star size={17} />}
          label="امتیاز کلی"
          value={`${review.rating} از ۵`}
        />
      </div>
    </section>
  </>
) : (
  <section>
    <h3 className="mb-3 text-sm font-bold text-foreground">
      اطلاعات اتاق
    </h3>

    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
      <InfoItem
        icon={<Building2 size={17} />}
        label="ساختمان"
        value={review.buildingName}
      />
      <InfoItem
        icon={<Building2 size={17} />}
        label="شماره اتاق"
        value={review.roomNumber}
      />
      <InfoItem
        icon={<CalendarDays size={17} />}
        label="تاریخ ثبت نظر"
        value={formattedDate}
      />
      <InfoItem
        icon={<Star size={17} />}
        label="امتیاز کلی"
        value={`${review.rating} از ۵`}
      />
    </div>
  </section>
)}

          {/* Review Content */}
          <section>
            <h3 className="mb-3 text-sm font-bold text-foreground">
              متن نظر
            </h3>

            <div className="rounded-xl border border-border p-4">
              <div className="mb-3 flex items-center justify-between gap-3">

                <div className="flex shrink-0 items-center gap-1">
                  {Array.from({ length: 5 }).map((_, index) => (
                    <Star
                      key={index}
                      size={15}
                      className={
                        index < review.rating
                          ? "fill-amber-400 text-amber-400"
                          : "text-muted-foreground/30"
                      }
                    />
                  ))}
                </div>
              </div>

              <p className="whitespace-pre-wrap text-sm leading-7 text-muted-foreground">
                {review.comment}
              </p>
            </div>
          </section>

        </div>

        {/* Footer Actions */}
        <div className="flex flex-wrap gap-2 border-t border-border p-5">

          {review.status !== "published" && (
            <button
              type="button"
              disabled={saving}
              onClick={() => void onStatusChange(review.id, review.type, "published")}
              className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl bg-emerald-600 px-4 py-3 text-sm font-medium text-white transition hover:bg-emerald-700"
            >
              <CheckCircle2 size={17} />
              انتشار نظر
            </button>
          )}

          {review.status !== "hidden" && (
            <button
              type="button"
              disabled={saving}
              onClick={() => void onStatusChange(review.id, review.type, "hidden")}
              className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl bg-red-500/10 px-4 py-3 text-sm font-medium text-red-500 transition hover:bg-red-500/20"
            >
              <EyeOff size={17} />
              مخفی کردن
            </button>
          )}

          {review.status !== "pending" && (
            <button
              type="button"
              disabled={saving}
              onClick={() => void onStatusChange(review.id, review.type, "pending")}
              className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl border border-border px-4 py-3 text-sm font-medium text-foreground transition hover:bg-card-secondary"
            >
              <Clock size={17} />
              انتقال به انتظار بررسی
            </button>
          )}

          <button
            type="button"
            onClick={onClose}
            className="rounded-xl border border-border px-5 py-3 text-sm font-medium text-foreground transition hover:bg-card-secondary"
          >
            بستن
          </button>
        </div>

      </div>
    </div>
  );
}

interface InfoItemProps {
  icon: React.ReactNode;
  label: string;
  value: string;
}

function InfoItem({
  icon,
  label,
  value,
}: InfoItemProps) {
  return (
    <div className="flex items-center gap-3 rounded-xl border border-border p-3">
      <div className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
        {icon}
      </div>

      <div className="min-w-0">
        <p className="text-xs text-muted-foreground">
          {label}
        </p>

        <p className="mt-1 truncate text-sm font-semibold text-foreground">
          {value}
        </p>
      </div>
    </div>
  );
}
