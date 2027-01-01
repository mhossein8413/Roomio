
"use client";

import { useState } from "react";

import {
  X,
  UserRound,
  GraduationCap,
  Phone,
  Mail,
  Building2,
  BedDouble,
  Moon,
  Sparkles,
  CheckCircle2,
  XCircle,
} from "lucide-react";

import type { Reservation } from "../types/reservation.types";

import CompatibilityScore from "./compatibilityScore";

interface ReservationDetailsDialogProps {
  reservation: Reservation;
  onClose: () => void;
  onDecision: (
    id: number,
    decision: "approved" | "rejected",
    reason?: string,
  ) => Promise<boolean>;
}

export default function ReservationDetailsDialog({
  reservation,
  onClose,
  onDecision,
}: ReservationDetailsDialogProps) {
  const [rejectionReason, setRejectionReason] = useState("");
  const [showRejectForm, setShowRejectForm] = useState(false);

  const { student, room, compatibility } = reservation;
  const lifestyle = student.lifestyle;

  const canReview = reservation.status === "pending";

  function handleApprove() {
    onDecision(reservation.id, "approved");
  }

  function handleReject() {
    if (!rejectionReason.trim()) return;

    onDecision(
      reservation.id,
      "rejected",
      rejectionReason,
    );
  }

  return (
    <div
      className="fixed inset-0 z-100 flex items-center justify-center overflow-y-auto bg-black/50 p-3 backdrop-blur-sm sm:p-5"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        dir="rtl"
        className="my-auto max-h-[92dvh] w-full max-w-3xl overflow-y-auto rounded-2xl border border-border bg-card shadow-2xl"
      >
        <div className="sticky top-0 z-10 flex items-center justify-between border-b border-border bg-card p-5">
          <div>
            <h2 className="font-bold text-foreground">
              بررسی درخواست رزرو
            </h2>

            <p className="mt-1 text-xs text-muted-foreground">
              کد پیگیری: {reservation.trackingCode}
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="بستن"
            className="flex size-9 items-center justify-center rounded-lg text-muted-foreground hover:bg-card-secondary"
          >
            <X size={19} />
          </button>
        </div>

        <div className="space-y-5 p-5">
          {/* Student */}
          <section className="rounded-xl border border-border p-4">
            <div className="mb-4 flex items-center gap-2">
              <UserRound size={19} className="text-primary" />

              <h3 className="font-bold text-foreground">
                اطلاعات دانشجو
              </h3>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <p className="text-xs text-muted-foreground">نام و نام خانوادگی</p>
                <p className="mt-1 text-sm font-semibold text-foreground">
                  {student.firstName} {student.lastName}
                </p>
              </div>

              <div>
                <p className="text-xs text-muted-foreground">شماره دانشجویی</p>
                <p className="mt-1 text-sm text-foreground">
                  {student.studentNumber}
                </p>
              </div>

              <div className="flex items-center gap-2">
                <Phone size={15} className="text-muted-foreground" />
                <span className="text-sm text-foreground">{student.phone}</span>
              </div>

              <div className="flex items-center gap-2">
                <Mail size={15} className="text-muted-foreground" />
                <span className="break-all text-sm text-foreground">{student.email}</span>
              </div>

              <div className="flex items-center gap-2">
                <GraduationCap size={16} className="text-muted-foreground" />
                <span className="text-sm text-foreground">
                  {student.major} · {student.degree}
                </span>
              </div>

              <div>
                <p className="text-xs text-muted-foreground">سال ورود</p>
                <p className="mt-1 text-sm text-foreground">
                  {student.entryYear.toLocaleString("fa-IR")}
                </p>
              </div>
            </div>
          </section>

          {/* Room */}
          <section className="rounded-xl border border-border p-4">
            <div className="mb-4 flex items-center gap-2">
              <Building2 size={19} className="text-primary" />

              <h3 className="font-bold text-foreground">
                اتاق درخواستی
              </h3>
            </div>

            <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
              <div>
                <p className="text-xs text-muted-foreground">ساختمان</p>
                <p className="mt-1 text-sm font-semibold text-foreground">
                  {room.building}
                </p>
              </div>

              <div>
                <p className="text-xs text-muted-foreground">شماره اتاق</p>
                <p className="mt-1 text-sm font-semibold text-foreground">
                  {room.roomNumber}
                </p>
              </div>

              <div>
                <p className="text-xs text-muted-foreground">طبقه</p>
                <p className="mt-1 text-sm text-foreground">
                  {room.floor.toLocaleString("fa-IR")}
                </p>
              </div>

              <div>
                <p className="text-xs text-muted-foreground">ظرفیت باقی‌مانده</p>
                <p className="mt-1 text-sm text-foreground">
                  {room.availableBeds.toLocaleString("fa-IR")} تخت
                </p>
              </div>
            </div>

            <div className="mt-4 flex items-center gap-2 rounded-lg bg-card-secondary p-3">
              <BedDouble size={17} className="text-primary" />
              <span className="text-sm text-foreground">
                {room.configuration || "اطلاعات چیدمان ثبت نشده است"}
              </span>
            </div>
          </section>

          {/* Lifestyle */}
          <section className="rounded-xl border border-border p-4">
            <div className="mb-4 flex items-center gap-2">
              <Moon size={19} className="text-primary" />

              <h3 className="font-bold text-foreground">
                ویژگی‌های سبک زندگی
              </h3>
            </div>

            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
              {[
                ["برنامه خواب", lifestyle?.sleepSchedule || "ثبت نشده"],
                ["حساسیت به نظافت", lifestyle?.cleanliness || "ثبت نشده"],
                ["تحمل سر و صدا", lifestyle?.noiseTolerance || "ثبت نشده"],
                ["عادت مطالعه", lifestyle?.studyHabit || "ثبت نشده"],
                ["روحیه اجتماعی", lifestyle?.socialPersonality || "ثبت نشده"],
                ["مصرف دخانیات", lifestyle?.smoking || "ثبت نشده"],
              ].map(([label, value]) => (
                <div key={label}>
                  <p className="text-xs text-muted-foreground">{label}</p>
                  <p className="mt-1 text-sm font-medium text-foreground">
                    {value}
                  </p>
                </div>
              ))}
            </div>

            <div className="mt-4 border-t border-border pt-3">
              <p className="text-xs text-muted-foreground">
                حساسیت‌های محیطی
              </p>

              <p className="mt-2 text-sm text-foreground">
                {(lifestyle?.sensitivities ?? []).join("، ") || "موردی ثبت نشده"}
              </p>
            </div>
          </section>

          {/* Compatibility */}
          <section className="rounded-xl border border-border p-4">
            <div className="mb-3 flex items-center gap-2">
              <Sparkles size={19} className="text-primary" />
              <h3 className="font-bold text-foreground">تحلیل سازگاری دانشجو با اتاق</h3>
            </div>
            {compatibility ? (
              <>
                <CompatibilityScore score={compatibility.score} level={compatibility.level} size="lg" />
                <p className="mt-4 text-sm leading-7 text-muted-foreground">{compatibility.summary}</p>
                <div className="mt-4 space-y-4">
                  {compatibility.factors.map((factor) => (
                    <div key={factor.title}>
                      <div className="mb-2 flex items-center justify-between gap-3">
                        <span className="text-xs font-semibold text-foreground">{factor.title}</span>
                        <span className="text-xs font-bold text-primary">{factor.score.toLocaleString("fa-IR")}٪</span>
                      </div>
                      <div className="grid grid-cols-2 gap-2 text-[11px] text-muted-foreground">
                        <p>ترجیح دانشجو: {factor.studentPreference}</p>
                        <p>شرایط اتاق: {factor.roomCondition}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </>
            ) : (
              <p className="text-sm text-muted-foreground">اطلاعات سازگاری هنوز توسط سرویس هوشمند محاسبه نشده است.</p>
            )}
          </section>

          {/* Rejection reason */}
          {reservation.status === "rejected" && (
            <div className="rounded-xl border border-red-500/20 bg-red-500/5 p-4">
              <p className="text-sm font-semibold text-red-600">
                دلیل رد درخواست
              </p>

              <p className="mt-2 text-sm text-foreground">
                {reservation.rejectionReason || "دلیلی ثبت نشده است."}
              </p>
            </div>
          )}

          {showRejectForm && canReview && (
            <div className="rounded-xl border border-red-500/20 p-4">
              <label className="mb-2 block text-sm font-semibold text-foreground">
                دلیل رد درخواست
              </label>

              <textarea
                rows={3}
                value={rejectionReason}
                onChange={(event) =>
                  setRejectionReason(event.target.value)
                }
                placeholder="دلیل رد درخواست را بنویسید..."
                className="w-full resize-none rounded-xl border border-border bg-background p-3 text-sm text-foreground outline-none focus:border-primary"
              />

              <p className="mt-2 text-xs text-muted-foreground">
                این توضیح برای ثبت نتیجه بررسی استفاده می‌شود.
              </p>
            </div>
          )}
        </div>

        {canReview && (
          <div className="sticky bottom-0 flex flex-col gap-3 border-t border-border bg-card p-5 sm:flex-row">
            <button
              type="button"
              onClick={handleApprove}
              disabled={room.availableBeds <= 0}
              className="flex h-11 flex-1 items-center justify-center gap-2 rounded-xl bg-emerald-600 px-4 text-sm font-semibold text-white transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <CheckCircle2 size={18} />
              تأیید درخواست
            </button>

            {!showRejectForm ? (
              <button
                type="button"
                onClick={() => setShowRejectForm(true)}
                className="flex h-11 flex-1 items-center justify-center gap-2 rounded-xl border border-red-500/30 px-4 text-sm font-semibold text-red-600 transition hover:bg-red-500/10"
              >
                <XCircle size={18} />
                رد درخواست
              </button>
            ) : (
              <button
                type="button"
                onClick={handleReject}
                disabled={!rejectionReason.trim()}
                className="h-11 flex-1 rounded-xl bg-red-600 px-4 text-sm font-semibold text-white transition hover:bg-red-700 disabled:cursor-not-allowed disabled:opacity-40"
              >
                ثبت رد درخواست
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
