"use client";

import {
  Bed as BedIcon,
  Check,
  Eye,
  ArrowLeft,
  ArrowLeftRight,
} from "lucide-react";

import type { Bed, Configuration } from "../types/types";
import { toPersianNumber } from "../../utils/room.utils";
import Image from "next/image";

function BedOption({
  bed,
  isSelected,
  bunk,
  disabled,
  onClick,
}: {
  bed: Bed;
  isSelected: boolean;
  bunk: boolean;
  disabled?: boolean;
  onClick: () => void;
}) {
  const bedColor = bed.color ?? "#699488";
  const statusLabel =
    bed.status === "available"
      ? "تخت آزاد"
      : bed.status === "occupied"
        ? bed.name || "ساکن دارد"
        : bed.status === "pending"
          ? "در انتظار بررسی"
          : "غیرقابل انتخاب";

  return (
    <button
      type="button"
      disabled={disabled}
      onClick={onClick}
      style={{ "--bed-color": bedColor } as React.CSSProperties}
      className={`flex items-center gap-2.5 rounded-[11px] border bg-card p-2.5 text-right text-[var(--text)] transition hover:border-[var(--bed-color)] hover:bg-[var(--surface-2)] disabled:cursor-not-allowed disabled:opacity-50 max-[580px]:gap-[7px] max-[580px]:p-[9px_7px] ${
 isSelected
 ? "border-[#75a78d] bg-[color-mix(in_srgb,#9ac6ab_10%,var(--surface))]"
 : "border-border"
 }`}
    >
      <span
        className="grid h-[37px] w-[37px] shrink-0 place-items-center overflow-hidden rounded-[9px]"
        style={{
          background: `color-mix(in srgb, ${bedColor} 16%, var(--surface))`,
          color: bedColor,
        }}
      >
        {bed.photo ? (
<div className="relative h-full w-full overflow-hidden">
  <Image
    src={bed.photo}
    alt={bed.name || "تصویر تخت"}
    fill
    unoptimized
    sizes="100vw"
    className="object-cover"
  />
</div>
        ) : (
          <BedIcon size={22} />
        )}
      </span>

      <div className="flex-1">
        <strong className="mb-[3px] block text-xs max-[580px]:text-xs">
          تخت شماره {toPersianNumber(bed.bed_number)}
          {bunk && (
            <small className="text-xs font-normal">
              · {bed.id % 2 === 0 ? "طبقه بالا" : "طبقه پایین"}
            </small>
          )}
        </strong>
        <span
          className={`block text-xs max-[580px]:text-xs ${
 isSelected ? "text-[#4d8f71]" : "text-[var(--muted)]"
 }`}
        >
          {statusLabel}
        </span>
      </div>

      <span
        className={`grid h-4 w-4 shrink-0 place-items-center rounded-full border ${
 isSelected
 ? "border-[#568e75] bg-[#568e75] text-white"
 : "border-border"
 }`}
      >
        {isSelected && <Check size={12} />}
      </span>
    </button>
  );
}

export function BedPicker({
  config,
  beds,
  selected,
  onSelect,
  reserved,
  onConfirm,
  isTransferMode = false,
  onRequestTransfer,
}: {
  config: Configuration;
  beds: Bed[];
  selected: number | null;
  onSelect: (bed: Bed) => void;
  reserved: boolean;
  onConfirm: () => void;
  isTransferMode?: boolean;
  onRequestTransfer?: () => void;
}) {
  const selectedBed = beds.find((bed) => bed.id === selected);
  const availableCount = beds.filter((bed) => bed.status === "available").length;

  const isActionDisabled = !selectedBed
    ? true
    : isTransferMode
      ? selectedBed.status !== "available" && selectedBed.status !== "occupied"
      : selectedBed.status !== "available" || reserved;

  return (
    <aside className="flex flex-col rounded-[13px] border border-border bg-card p-[21px_18px_14px] shadow-[var(--shadow)] max-[1200px]:p-[17px_14px_13px] max-[1020px]:p-5">
      <div className="flex items-center gap-2.5">
        <span className="grid h-[39px] w-[39px] shrink-0 place-items-center rounded-[11px] bg-[var(--primary-soft)] text-primary">
          <BedIcon size={21} />
        </span>
        <div>
          <h2 className="mb-1 text-sm">
            {isTransferMode ? "انتخاب تخت مقصد" : "انتخاب تخت"}
          </h2>
          <p className="m-0 text-xs text-[var(--muted)]">
            {isTransferMode
              ? "تخت خالی یا دارای ساکن را برای جابه‌جایی انتخاب کن"
              : "وضعیت و ظرفیت تخت‌های اتاق"}
          </p>
        </div>
      </div>

      <div className="mb-2.5 mt-px flex items-center justify-between border-b border-border py-4 text-xs text-[var(--muted)]">
        <span>
          ظرفیت اتاق{" "}
          <b className="mr-1.5 text-xs text-[var(--text)]">
            {toPersianNumber(config.capacity)} نفر
          </b>
        </span>
        <span className="flex items-center gap-1 rounded-md bg-[#eef6ee] px-[7px] py-1 text-xs text-[#418969] dark:bg-[#1c3b30] dark:text-[#9bc4a9]">
          <i className="h-1 w-1 rounded-full bg-current" />
          {toPersianNumber(availableCount)} تخت آزاد
        </span>
      </div>

      {beds.length > 0 ? (
        <div className="grid max-h-[365px] gap-[9px] overflow-y-auto p-0.5 max-[1020px]:grid-cols-2 max-[580px]:gap-2">
          {beds.map((bed) => (
            <BedOption
              key={bed.id}
              bed={bed}
              isSelected={selected === bed.id}
              bunk={config.bunk}
              disabled={
                isTransferMode
                  ? bed.status !== "available" && bed.status !== "occupied"
                  : bed.status === "pending" || bed.status === "unavailable"
              }
              onClick={() => onSelect(bed)}
            />
          ))}
        </div>
      ) : (
        <p className="py-8 text-center text-xs text-[var(--muted)]">
          اطلاعات تخت‌های این اتاق در دسترس نیست.
        </p>
      )}

      {selectedBed && (
        <>
          <div className="my-[13px] mb-[15px] flex items-center gap-[7px] rounded-[9px] bg-[var(--surface-2)] p-2.5 text-[var(--text-2)]">
            {selectedBed.status === "available" ? (
              <Check size={16} className="shrink-0 text-primary" />
            ) : (
              <Eye size={16} className="shrink-0 text-primary" />
            )}
            <p className="m-0 text-xs leading-[1.9]">
              {isTransferMode
                ? selectedBed.status === "available"
                  ? "این تخت خالی است؛ درخواست مستقیماً برای بررسی مدیریت ارسال می‌شود."
                  : selectedBed.status === "occupied"
                    ? "این تخت ساکن دارد؛ درخواست ابتدا برای موافقت ساکن فعلی ارسال می‌شود."
                    : "این تخت در حال حاضر قابل انتخاب نیست."
                : selectedBed.status === "available"
                  ? "این تخت آزاد است و امکان ثبت درخواست آن وجود دارد."
                  : selectedBed.status === "occupied"
                    ? "این تخت ساکن دارد. برای مشاهده اطلاعات او روی تخت کلیک کن."
                    : "این تخت در حال حاضر امکان دریافت درخواست جدید ندارد."}
            </p>
          </div>

          <button
            type="button"
            disabled={isActionDisabled}
            onClick={isTransferMode ? onRequestTransfer : onConfirm}
            className="mt-auto flex h-[42px] w-full items-center justify-center gap-2 rounded-[10px] bg-primary p-1 text-sm font-medium text-white disabled:cursor-not-allowed disabled:border disabled:border-border disabled:bg-[var(--surface-2)] disabled:text-[var(--muted)]"
          >
            {isTransferMode ? (
              <>
                <ArrowLeftRight size={17} />
                ثبت درخواست جابه‌جایی
              </>
            ) : (
              <>
                <BedIcon size={18} />
                انتخاب تخت شماره {toPersianNumber(selectedBed.bed_number)}
                <ArrowLeft size={17} className="mr-auto" />
              </>
            )}
          </button>
        </>
      )}

      <p className="mb-0 mt-[9px] text-center text-xs leading-[1.8] text-[var(--muted)]">
        انتخاب تخت به معنی تأیید نهایی درخواست نیست.
      </p>
    </aside>
  );
}
