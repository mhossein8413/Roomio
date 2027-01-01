
"use client";

import { User, Clock, Star, ArrowLeft } from "lucide-react";
import { useState } from "react";

import type { RoomBed, Roommate } from "../types/types";
import { toPersianNumber } from "../../utils/room.utils";
import Image from "next/image";

export function StudentProfile({
  bed,
  roommate,
  selectedId,
}: {
  bed: RoomBed;
  roommate: Roommate | null;
  selectedId: number;
  bunk: boolean;
  onClose?: () => void;
}) {
  const [fullProfile, setFullProfile] = useState(false);

  const student = bed.student;

if (!roommate) {
  return (
    <div className="p-4 text-center">
      <User size={30} className="mx-auto mb-3" />
      <p>اطلاعات دانشجوی ساکن این تخت در دسترس نیست.</p>
    </div>
  );
}
  if (bed.status !== "occupied" || !student) {
    return (
      <>
        <span className="mx-auto mt-2.5 mb-[19px] grid h-[68px] w-[68px] place-items-center rounded-[19px] bg-[var(--primary-soft)] text-primary">
          <User size={30} />
        </span>

        <h2 id="room-dialog-title" className="mb-1.5 text-center text-xl">
          تخت شماره {toPersianNumber(selectedId)}
        </h2>

        <p className="mb-5 text-center text-sm text-[var(--text-2)]">
          اطلاعات دانشجویی برای این تخت در دسترس نیست.
        </p>
      </>
    );
  }

  const lifestyle = roommate?.lifestyle;

  const lifestyleItems = [
    ["برنامه خواب", lifestyle?.sleepSchedule],
    ["حساسیت به نظافت", lifestyle?.cleanlinessSensitivity],
    ["تحمل سروصدا", lifestyle?.noiseTolerance],
    ["عادت مطالعه", lifestyle?.studyHabits],
    ["سطح اجتماعی", lifestyle?.socialLevel],
    ["سیاست مهمان", lifestyle?.guestPolicy],
    ["عادت استعمال دخانیات", lifestyle?.smokingHabit],
  ].filter((item): item is [string, string] => Boolean(item[1]));

  const interests = lifestyle?.interests ?? [];
  const sensitivities = lifestyle?.sensitivities ?? [];

  return (
    <div className="mx-3 mb-2">
      {student.profileImage ? (
<div className="relative mx-auto mt-1 mb-3.5 h-[83px] w-[83px] overflow-hidden rounded-[24px] border-4 border-[var(--surface)] shadow-[0_0_0_1px_var(--border),0_8px_18px_#213f4712]">
  <Image
    src={student.profileImage}
    alt={student.fullName}
    fill
    unoptimized
    sizes="83px"
    className="object-cover"
  />
</div>
      ) : (
        <span className="mx-auto mt-1 mb-3.5 grid h-[83px] w-[83px] place-items-center rounded-[24px] bg-[var(--primary-soft)] text-primary">
          <User size={35} />
        </span>
      )}

      <span className="block text-center text-xs text-[var(--muted)]">
        ساکن تخت شماره {toPersianNumber(bed.bed_number)}
      </span>

      <h2 id="room-dialog-title" className="my-1.5 text-center text-xl">
        {student.fullName}
      </h2>

      <p className="mb-5 text-center text-sm text-[var(--text-2)]">
        {student.major || "رشته تحصیلی ثبت نشده"}
        {student.degree ? ` · ${student.degree}` : ""}
      </p>

      {student.compatibilityPercent !== null && (
        <div className="flex items-center justify-between rounded-[12px] border border-[var(--border)] bg-[var(--surface-2)] p-[13px] text-right">
          <span className="text-sm">
            میزان سازگاری
            <small className="mt-1 block text-xs text-[var(--muted)]">
              بر اساس اطلاعات ثبت‌شده
            </small>
          </span>

          <strong className="text-2xl text-[var(--primary)]">
            {toPersianNumber(student.compatibilityPercent)}٪
          </strong>
        </div>
      )}

      {roommate?.compatibilityReason && (
        <p className="my-3 text-xs leading-[2] text-[var(--text-2)]">
          {roommate.compatibilityReason}
        </p>
      )}

      {roommate?.description && (
        <section className="mt-[18px] rounded-[12px] border border-[var(--border)] p-[15px] text-right">
          <h3 className="mb-2.5 flex items-center gap-1.5 text-sm">
            <User size={15} className="text-[var(--primary)]" />
            کمی درباره من
          </h3>

          <p className="m-0 text-xs leading-[2] text-[var(--text-2)]">
            {roommate.description}
          </p>
        </section>
      )}

      <section className="mt-[18px] rounded-[12px] border border-[var(--border)] p-[15px] text-right">
        <h3 className="mb-2.5 flex items-center gap-1.5 text-sm">
          <Clock size={15} className="text-[var(--primary)]" />
          سبک زندگی و عادت‌ها
        </h3>

        {lifestyleItems.length > 0 ? (
          <dl className="m-0">
            {lifestyleItems.map(([label, value]) => (
              <div
                key={label}
                className="flex justify-between gap-2 border-b border-[var(--border)] py-2 text-xs"
              >
                <dt className="text-[var(--muted)]">{label}</dt>
                <dd className="m-0 text-[var(--text-2)]">{value}</dd>
              </div>
            ))}
          </dl>
        ) : (
          <p className="text-xs text-[var(--muted)]">
            اطلاعات سبک زندگی ثبت نشده است.
          </p>
        )}

        {sensitivities.length > 0 && (
          <div className="mt-4">
            <h4 className="mb-2 text-xs">حساسیت‌ها</h4>
            <div className="flex flex-wrap gap-1.5">
              {sensitivities.map((item) => (
                <span
                  key={item}
                  className="rounded-[7px] bg-[var(--surface-2)] px-2.5 py-[5px] text-xs"
                >
                  {item}
                </span>
              ))}
            </div>
          </div>
        )}

        {interests.length > 0 && (
          <div className="mt-4">
            <h4 className="mb-2 flex items-center gap-1.5 text-xs">
              <Star size={14} className="text-[var(--primary)]" />
              علایق
            </h4>

            <div className="flex flex-wrap gap-1.5">
              {interests.map((interest) => (
                <span
                  key={interest}
                  className="rounded-[7px] bg-[var(--primary-soft)] px-2.5 py-[5px] text-xs text-[var(--primary)]"
                >
                  {interest}
                </span>
              ))}
            </div>
          </div>
        )}

        {fullProfile && (
          <div className="mt-4 space-y-2 text-xs text-[var(--text-2)]">
            {roommate.studentNumber && (
              <p>شماره دانشجویی: {roommate.studentNumber}</p>
            )}

            {roommate.entryYear && (
              <p>سال ورود: {toPersianNumber(roommate.entryYear)}</p>
            )}
          </div>
        )}
      </section>

      {roommate?.reviewStats && (
        <div className="mt-[18px] rounded-[12px] bg-[var(--surface-2)] p-[15px] text-right">
          <h3 className="flex items-center justify-between text-sm">
            امتیاز نظرات دانشجو
            <span className="text-xs text-[#b2915c]">
              {toPersianNumber(
                roommate.reviewStats.averageRating.toFixed(1),
              )}{" "}
              ★
            </span>
          </h3>

          <p className="text-xs text-[var(--muted)]">
            {toPersianNumber(roommate.reviewStats.totalReviews)} نظر ثبت‌شده
          </p>
        </div>
      )}

      <button
        type="button"
        onClick={() => setFullProfile((previous) => !previous)}
        className="mt-3.5 flex w-full items-center justify-center gap-2 rounded-[10px] bg-[var(--primary)] py-3 text-sm text-white"
      >
        {fullProfile ? "نمایش خلاصه پروفایل" : "مشاهده اطلاعات بیشتر"}
        <ArrowLeft size={16} />
      </button>
    </div>
  );
}
