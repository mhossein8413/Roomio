import { Star, Building2 } from "lucide-react";
import type { RoomMeta } from "../types/types";
import { toPersianNumber } from "../../utils/room.utils";

export function RoomHeader({
  meta,
  saved,
  onToggleSave,
}: {
  meta: RoomMeta;
  saved: boolean;
  onToggleSave: () => void;
}) {
  return (
    <div className="flex items-start justify-between gap-5 max-[580px]:flex-col max-[580px]:gap-4 mb-[26px] max-[580px]:mb-5">
      <div>
        <div className="mb-1.5 text-xs font-semibold text-[var(--primary)]">
          فضای تازه، تجربه‌ای بهتر
        </div>
        <h1 className="mb-[7px] flex items-center gap-4 text-3xl font-extrabold tracking-[-0.8px] text-[var(--navy,#223e48)] dark:text-[var(--navy,#dbe9e5)] max-[580px]:text-2xl">
          اتاق {meta.number}
          <span className="border-r border-[var(--border)] pr-[15px] text-sm font-medium tracking-normal text-[var(--text-2)] max-[580px]:text-sm">
            {meta.building}
          </span>
        </h1>
        <p className="flex items-center gap-[7px] text-xs text-[var(--muted)] max-[580px]:flex-wrap max-[580px]:text-xs">
          <Building2 size={15} /> {meta.campus}
          <i className="mx-[3px] h-[3px] w-[3px] rounded-full bg-[var(--muted)]" />
          {meta.floor}
          <i className="mx-[3px] h-[3px] w-[3px] rounded-full bg-[var(--muted)]" />
          {meta.genderLabel}
        </p>
      </div>

      <div className="flex items-center gap-[15px] max-[1200px]:gap-2.5 max-[580px]:w-full max-[580px]:justify-between">
        <button
          onClick={onToggleSave}
          aria-pressed={saved}
          className={`flex items-center gap-[7px] rounded-[10px] border px-[13px] py-2.5 text-xs transition ${
 saved
 ? "border-[var(--primary)] bg-[var(--primary-soft)] text-[var(--primary)]"
 : "border-[var(--border)] bg-[var(--surface)] text-[var(--text-2)]"
 }`}
        >
          <Star size={17} className={saved ? "fill-current" : ""} />
          {saved ? "ذخیره شد" : "ذخیره اتاق"}
        </button>
        <span className="flex items-center gap-[5px] text-sm">
          <Star size={17} className="fill-[#ddb46b] text-[#ddb46b]" />
          <b>{toPersianNumber(meta.rating).replace(/٫/g, "٫")}</b>
          <small className="text-xs text-[var(--muted)] max-[1200px]:hidden max-[580px]:inline">
            از ۵ · {toPersianNumber(meta.ratingCount)} نظر
          </small>
        </span>
      </div>
    </div>
  );
}