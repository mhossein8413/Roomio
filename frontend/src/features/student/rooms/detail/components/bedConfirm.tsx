import { Bed as BedIcon, Check } from "lucide-react";

import type { RoomBed } from "../types/types";
import { toPersianNumber } from "../../utils/room.utils";

export function BedConfirm({
  bed,
  selectedId,
  bunk,
  reserved,
  loading,
  error,
  roomNumber,
  building,
  floor,
  onConfirm,
}: {
  bed: RoomBed;
  selectedId: number;
  bunk: boolean;
  reserved: boolean;
  loading: boolean;
  error: string | null;
  roomNumber: string;
  building: string;
  floor: number;
  onClose: () => void;
  onConfirm: () => void;
}) {
  const isAvailable = bed.status === "available";
  const isBusy = loading || reserved;

  return (
    <>
      <span className="mx-auto mt-2.5 mb-[19px] grid h-17 w-17 place-items-center rounded-[19px] bg-[var(--primary-soft)] text-primary">
        <BedIcon size={30} />
      </span>

      <h2 id="room-dialog-title" className="my-1.5 text-xl">
        تأیید درخواست رزرو تخت
      </h2>

      <p className="mb-5 text-sm text-[var(--text-2)]">
        تخت شماره {toPersianNumber(bed.bed_number)}، اتاق{" "}
        {toPersianNumber(roomNumber)}
      </p>

      <div className="grid gap-2 rounded-[10px] bg-[var(--surface-2)] p-4 text-sm text-[var(--text-2)]">
        <span>{building}</span>
        <span>طبقه {toPersianNumber(floor)}</span>
        <span>
          {bunk
            ? selectedId % 2
              ? "دوطبقه، پایین"
              : "دوطبقه، بالا"
            : "یک‌نفره"}
        </span>
      </div>

      <p className="my-[18px] text-xs leading-loose text-[var(--muted)]">
        پس از ثبت درخواست، رزرو برای بررسی مدیریت ارسال می‌شود و تا زمان تأیید
        مدیریت، قطعی نخواهد بود.
      </p>

      {error && (
        <p role="alert" className="mb-3 rounded-lg bg-destructive/10 p-3 text-xs leading-6 text-destructive">
          {error}
        </p>
      )}

      <button
        type="button"
        disabled={!isAvailable || isBusy}
        onClick={onConfirm}
        className="flex w-full items-center justify-center gap-2 rounded-[10px] bg-primary py-3 text-sm text-white disabled:cursor-not-allowed disabled:opacity-50"
      >
        {loading
          ? "در حال ثبت درخواست..."
          : reserved
            ? "درخواست ثبت شده است"
            : "تأیید و ثبت درخواست رزرو"}
        <Check size={17} />
      </button>
    </>
  );
}
