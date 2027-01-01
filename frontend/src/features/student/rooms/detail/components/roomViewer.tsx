import { Grid3x3, Plus, Minus } from "lucide-react";

import type { Bed, Configuration } from "../types/types";
import { toPersianNumber } from "../../utils/room.utils";

import RoomFrontView from "../visual/roomFrontView";
import FloorPlan from "../visual/floorPlan";
import { statusInfo } from "../data/statusInfo";

export function RoomViewer({
  config,
  beds,
  selected,
  onSelect,
  zoom,
  setZoom,
  roomNumber,
  area,
}: {
  config: Configuration;
  beds: Bed[];
  selected: number ;
  onSelect: (bed: Bed) => void;
  zoom: number;
  setZoom: (zoom: number) => void;
  configurations: Configuration[];
  configurationId: string;
  onConfigurationChange: (id: string) => void;
  roomNumber: string;
  area: number | null;
}) {
  return (
    <section className="overflow-hidden rounded-[13px] border border-[var(--border)] bg-[var(--surface)] shadow-[var(--shadow)]">
      <div className="flex items-center justify-between gap-2.5 border-b border-[var(--border)] px-5 py-[17px] max-[1200px]:p-[15px] max-[580px]:px-3 max-[580px]:py-3.5">
        <div className="flex items-center gap-2.5">
          <span className="grid h-[35px] w-[35px] place-items-center rounded-[10px] bg-[var(--primary-soft)] text-[var(--primary)]">
            <Grid3x3 size={19} />
          </span>

          <div>
            <h2 className="mb-1 text-sm font-bold max-[1200px]:text-xs">
              پلان اتاق و جانمایی تخت‌ها
            </h2>

            <p className="m-0 text-xs text-[var(--muted)]">
              برای مشاهده وضعیت تخت‌ها روی آن‌ها کلیک کن.
            </p>
          </div>
        </div>

        <span className="flex items-center gap-[5px] whitespace-nowrap text-xs text-[var(--text-2)] max-[1200px]:hidden">
          <i className="h-[5px] w-[5px] rounded-full bg-[#65a78e]" />
          نمای تعاملی
        </span>
      </div>

      <div className="relative isolate h-[425px] overflow-hidden bg-[radial-gradient(ellipse_at_50%_40%,#fcfbf7_0%,#f3f2ed_67%,#eeeee8_100%)] dark:bg-[radial-gradient(ellipse_at_50%_40%,#e4e5dc_0%,#cccec6_100%)] max-[1200px]:h-[385px] max-[580px]:h-[350px]">
        <div className="absolute right-[17px] top-4 z-[1] flex items-center gap-[7px] rounded-lg border border-white bg-white/70 px-2.5 py-[7px] text-xs text-[#4d635d] backdrop-blur max-[580px]:right-2.5 max-[580px]:top-2.5 max-[580px]:text-xs">
          <span className="h-[5px] w-[5px] rounded-full bg-[#5d8a77]" />
          اتاق {toPersianNumber(roomNumber)}
          {area !== null && (
            <b className="border-r border-[#d9dfd6] pr-[7px] text-xs font-normal text-[#8a958d]">
              {toPersianNumber(area)} مترمربع
            </b>
          )}
        </div>

        {config.id === "single4" ||
        config.id === "bunk4" ||
        config.id === "bunk6" ||
        config.id === "bunk8" ? (
          <FloorPlan
            config={config}
            beds={beds}
            selected={selected}
            onSelect={onSelect}
            zoom={zoom}
          />
        ) : (
          <RoomFrontView
            config={config}
            beds={beds}
            selected={selected}
            onSelect={onSelect}
            zoom={zoom}
          />
        )}

        <div className="absolute left-4 top-4 flex flex-col overflow-hidden rounded-[10px] border border-white bg-white/90 shadow-[0_4px_12px_#243b3310] max-[580px]:left-2.5 max-[580px]:top-2.5">
          <button
            type="button"
            onClick={() => setZoom(Math.min(1.2, zoom + 0.1))}
            aria-label="بزرگ‌نمایی"
            className="grid h-8 w-8 place-items-center border-b border-[#e7e9e2] bg-transparent text-lg text-[#5a6b62] hover:bg-[#e4eee6]"
          >
            <Plus size={18} />
          </button>

          <button
            type="button"
            onClick={() => setZoom(1)}
            aria-label="بازنشانی نما"
            className="grid h-8 w-8 place-items-center border-b border-[#e7e9e2] bg-transparent text-lg text-[#5a6b62] hover:bg-[#e4eee6]"
          >
            <Grid3x3 size={17} />
          </button>

          <button
            type="button"
            onClick={() => setZoom(Math.max(0.8, zoom - 0.1))}
            aria-label="کوچک‌نمایی"
            className="grid h-8 w-8 place-items-center bg-transparent text-lg text-[#5a6b62] hover:bg-[#e4eee6]"
          >
            <Minus size={18} />
          </button>
        </div>

        <span className="pointer-events-none absolute bottom-[13px] left-0 right-0 text-center text-xs text-[var(--muted)]">
          {config.bunk
            ? "بالا و پایین هر تخت، جداگانه قابل انتخاب است."
            : "روی تخت یا تصویر ساکن کلیک کنید."}
        </span>
      </div>

      <div className="flex min-h-[46px] items-center justify-center gap-[21px] border-t border-[var(--border)] bg-[var(--surface)] max-[580px]:gap-3">
        {Object.values(statusInfo).map((status) => (
          <span
            key={status.label}
            className="flex items-center gap-1.5 text-xs text-[var(--text-2)]"
          >
            <i
              className="h-[7px] w-[7px] rounded-[3px]"
              style={{ background: status.color }}
            />
            {status.label}
          </span>
        ))}
      </div>
    </section>
  );
}
