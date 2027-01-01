"use client";

import {
  Bed as BedIcon,
  MapPin,
  Calendar,
  Clock,
  Users,
  Eye,
  CheckCircle2,
  Sun,
} from "lucide-react";
import type { CurrentRoomInfo, Roommate } from "../types/types";
import { toPersianNumber } from "@/src/utiles/utile.data.number";
import { toPersianDate } from "@/src/utiles/utile.data.number";

export function MyBedCard({
  info,
  roommates,
}: {
  info: CurrentRoomInfo;
  roommates: Roommate[];
}) {
  const onlineCount = roommates.filter((r) => r.online).length;

  return (
    <section className="overflow-hidden rounded-[13px] border border-[var(--border)] bg-[var(--surface)] shadow-[var(--shadow)]">
      {/* Header */}
      <div className="flex items-center justify-between gap-2.5 border-b border-[var(--border)] px-5 py-[17px] max-[580px]:px-3 max-[580px]:py-3.5">
        <div className="flex items-center gap-2.5">
          <span className="grid h-[35px] w-[35px] place-items-center rounded-[10px] bg-[var(--primary-soft)] text-[var(--primary)]">
            <BedIcon size={19} />
          </span>
          <div>
            <h2 className="mb-1 text-xl font-bold max-[580px]:text-sm">
              تخت من
            </h2>
            <p className="m-0 text-xs text-[var(--muted)] max-[580px]:text-xs">
              اطلاعات تخت و جایگاه شما در اتاق {info.roomNumber}
            </p>
          </div>
        </div>
        <span className="flex items-center gap-1.5 rounded-[8px] bg-[color-mix(in_srgb,var(--success)_10%,transparent)] px-2.5 py-1.5 text-xs font-semibold text-[var(--success)] max-[580px]:text-xs">
          <CheckCircle2 size={13} />
          {info.ownBedNote}
        </span>
      </div>

      {/* Body */}
      <div className="relative isolate overflow-hidden bg-[radial-gradient(ellipse_at_30%_20%,color-mix(in_srgb,var(--primary-soft)_60%,var(--surface))_0%,var(--surface)_70%)] px-5 py-6 max-[580px]:px-4 max-[580px]:py-5">
        {/* Decorative circle */}
        <div
          aria-hidden
          className="pointer-events-none absolute -left-16 -top-16 h-[220px] w-[220px] rounded-full border-[32px] border-[color-mix(in_srgb,var(--primary)_6%,transparent)]"
        />
        <div
          aria-hidden
          className="pointer-events-none absolute -bottom-20 -right-20 h-[260px] w-[260px] rounded-full bg-[color-mix(in_srgb,var(--primary-soft)_40%,transparent)] blur-3xl"
        />

        <div className="relative z-[1] flex items-start gap-5 max-[720px]:flex-col max-[720px]:gap-4">
          {/* Bed visual */}
          <div className="relative shrink-0">
            <div className="grid h-[120px] w-[120px] place-items-center rounded-[24px] border-2 border-[var(--primary)] bg-[var(--surface)] shadow-[0_8px_24px_color-mix(in_srgb,var(--primary)_20%,transparent)] max-[580px]:h-[100px] max-[580px]:w-[100px]">
              <div className="text-center">
                <BedIcon size={32} className="mx-auto text-[var(--primary)]" />
                <strong className="mt-2 block text-base font-extrabold text-[var(--primary)] max-[580px]:text-sm">
                  {info.ownBed || "تخت"}
                </strong>
                <span className="block text-xs text-[var(--muted)]">
                  تخت شما
                </span>
              </div>
            </div>
            {info.side ? (
              <span className="absolute -bottom-2 left-1/2 flex -translate-x-1/2 items-center gap-1 rounded-full bg-[var(--primary)] px-2.5 py-1 text-xs font-semibold text-white shadow-lg">
                <Sun size={10} /> {info.side}
              </span>
            ) : null}
          </div>

          {/* Info */}
          <div className="flex-1">
            <h3 className="mb-1 text-base font-bold text-[var(--navy,#223e48)] dark:text-[var(--navy,#dbe9e5)] max-[580px]:text-sm">
              {info.ownBed}
            </h3>
            <p className="mb-4 flex items-center gap-1.5 text-xs text-[var(--text-2)] max-[580px]:text-xs">
              <MapPin size={13} />
              {info.building} · {info.floor} · {info.side}
            </p>

            <div className="grid grid-cols-3 gap-2 max-[720px]:grid-cols-3 max-[580px]:grid-cols-1">
              <div className="rounded-[10px] border border-[var(--border)] bg-[color-mix(in_srgb,var(--surface)_70%,transparent)] p-2.5 backdrop-blur">
                <div className="mb-1 flex items-center gap-1 text-[var(--primary)]">
                  <Calendar size={13} />
                  <span className="text-xs text-[var(--muted)]">
                    شروع اقامت
                  </span>
                </div>
                <strong className="block text-xs">
                  {toPersianDate(info.staySince)}
                </strong>
              </div>

              <div className="rounded-[10px] border border-[var(--border)] bg-[color-mix(in_srgb,var(--surface)_70%,transparent)] p-2.5 backdrop-blur">
                <div className="mb-1 flex items-center gap-1 text-[var(--primary)]">
                  <Clock size={13} />
                  <span className="text-xs text-[var(--muted)]">
                    مدت اقامت
                  </span>
                </div>
                <strong className="block text-xs">
                  {toPersianNumber(info.stayDays)} روز
                </strong>
              </div>

              <div className="rounded-[10px] border border-[var(--border)] bg-[color-mix(in_srgb,var(--surface)_70%,transparent)] p-2.5 backdrop-blur">
                <div className="mb-1 flex items-center gap-1 text-[var(--primary)]">
                  <Users size={13} />
                  <span className="text-xs text-[var(--muted)]">
                    هم‌اتاقی‌ها
                  </span>
                </div>
                <strong className="block text-xs">
                  {toPersianNumber(roommates.length)} نفر ·{" "}
                  {toPersianNumber(onlineCount)} آنلاین
                </strong>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between gap-3 border-t border-[var(--border)] px-5 py-3 max-[580px]:flex-col max-[580px]:items-stretch max-[580px]:px-3">
        <p className="m-0 text-xs leading-[1.8] text-[var(--muted)] max-[580px]:text-xs">
          برای تغییر تخت یا درخواست جابجایی، از بخش «دسترسی سریع» استفاده کنید.
        </p>
        <button
          type="button"
          onClick={() =>
            document
              .getElementById("room-rating")
              ?.scrollIntoView({ behavior: "smooth" })
          }
          className="flex items-center justify-center gap-1.5 rounded-[9px] border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-xs text-[var(--primary)] hover:bg-[var(--primary-soft)] max-[580px]:w-full"
        >
          <Eye size={14} /> مشاهده امتیاز اتاق
        </button>
      </div>
    </section>
  );
}