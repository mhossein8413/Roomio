"use client";

import { Building2, Bed as BedIcon, CheckCircle2 } from "lucide-react";
import type { CurrentRoomInfo } from "../types/types";

export function MyRoomHero({ info }: { info: CurrentRoomInfo }) {
  const locationParts = [info.building, info.floor, info.side].filter(Boolean);

  return (
    <section className="relative flex min-h-[124px] items-center justify-between gap-5 overflow-hidden rounded-[17px] border border-[color-mix(in_srgb,var(--primary)_13%,var(--border))] bg-[linear-gradient(115deg,var(--surface-2),color-mix(in_srgb,var(--primary-soft)_52%,var(--surface)))] p-[22px_25px] max-[720px]:flex-col max-[720px]:items-start max-[500px]:p-[18px]">
      <div
        aria-hidden
        className="pointer-events-none absolute -right-12 -top-16 size-45 rounded-full border-[28px] border-primary/5"
      />
      <div className="relative z-[1]">
        <span className="flex items-center gap-1.5 text-xs font-semibold text-[var(--primary)]">
          <i className="h-1.5 w-1.5 rounded-full bg-[var(--success)] shadow-[0_0_0_4px_color-mix(in_srgb,var(--success)_10%,transparent)]" />
          اقامت شما تأیید شده است
        </span>
        <h1 className="my-2 flex items-center gap-[11px] text-2xl font-extrabold text-[var(--navy,#223e48)] dark:text-[var(--navy,#dbe9e5)]">
          اتاق من
          {info.roomNumber ? (
            <small className="border-r border-[var(--border)] pr-[11px] text-sm font-medium text-[var(--text-2)]">
              اتاق {info.roomNumber}
            </small>
          ) : null}
        </h1>
        {locationParts.length > 0 ? (
          <p className="m-0 flex items-center gap-1.5 text-xs text-[var(--text-2)]">
            <Building2 size={15} /> {locationParts.join(" · ")}
          </p>
        ) : null}
      </div>

      <div className="relative z-[1] flex min-w-[285px] items-center gap-2.5 rounded-[13px] border border-[color-mix(in_srgb,var(--primary)_15%,var(--border))] bg-[color-mix(in_srgb,var(--surface)_88%,transparent)] p-3 shadow-[var(--shadow)] max-[720px]:w-full max-[720px]:min-w-0">
        <span className="grid h-10 w-10 place-items-center rounded-[10px] bg-[var(--primary-soft)] text-[var(--primary)]">
          <BedIcon size={21} />
        </span>
        <div className="flex-1">
          <small className="block text-xs text-[var(--muted)]">
            تخت فعلی شما
          </small>
          <strong className="mt-[3px] block text-sm">
            {info.ownBed || "—"}
          </strong>
        </div>
        {info.ownBedNote ? (
          <b className="flex items-center gap-[3px] rounded-[7px] bg-[color-mix(in_srgb,var(--success)_9%,transparent)] px-[7px] py-[5px] text-xs text-[var(--success)]">
            <CheckCircle2 size={14} /> {info.ownBedNote}
          </b>
        ) : null}
      </div>
    </section>
  );
}