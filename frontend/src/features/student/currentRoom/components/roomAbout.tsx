"use client";

import {
  CheckCircle2,
  Eye,
  Wifi,
  Snowflake,
  Armchair,
  DoorClosed,
  Sun,
  BookOpen,
  Sofa,
  Bath,
  Wind,
  Lamp,
  Refrigerator,
  Tv,
  type LucideIcon,
} from "lucide-react";
import type { RoomDetailTab } from "../../rooms/detail/types/types";
import type { CurrentRoomInfo } from "../types/types";

const iconMap: Record<string, LucideIcon> = {
  WIFI: Wifi,
  Wifi: Wifi,
  AC: Snowflake,
  AIR_CONDITIONER: Snowflake,
  Snowflake: Snowflake,
  CHAIR: Armchair,
  Armchair: Armchair,
  DESK: BookOpen,
  STUDY: BookOpen,
  BookOpen: BookOpen,
  BALCONY: Sun,
  WINDOW: Sun,
  Sun: Sun,
  DOOR: DoorClosed,
  DoorClosed: DoorClosed,
  SOFA: Sofa,
  BATH: Bath,
  PRIVATE_BATH: Bath,
  FAN: Wind,
  LAMP: Lamp,
  FRIDGE: Refrigerator,
  REFRIGERATOR: Refrigerator,
  TV: Tv,
};

function resolveAmenityIcon(codeOrName?: string): LucideIcon {
  if (!codeOrName) return Wifi;
  const key = codeOrName.trim();
  if (iconMap[key]) return iconMap[key];
  const upper = key.toUpperCase().replace(/\s+/g, "_");
  if (iconMap[upper]) return iconMap[upper];
  // heuristic on Persian/English labels
  const lower = key.toLowerCase();
  if (lower.includes("wifi") || lower.includes("وای") || lower.includes("اینترنت"))
    return Wifi;
  if (lower.includes("کولر") || lower.includes("air") || lower.includes("برودت"))
    return Snowflake;
  if (lower.includes("بالکن") || lower.includes("balcony") || lower.includes("پنجره"))
    return Sun;
  if (lower.includes("حمام") || lower.includes("bath") || lower.includes("سرویس"))
    return Bath;
  if (lower.includes("میز") || lower.includes("مطالعه") || lower.includes("desk"))
    return BookOpen;
  if (lower.includes("صندلی") || lower.includes("مبل")) return Armchair;
  if (lower.includes("یخچال") || lower.includes("fridge")) return Refrigerator;
  return Wifi;
}

type AmenityItem = { id?: number; code?: string; name: string; description?: string };

function normalizeAmenities(
  amenities: CurrentRoomInfo["amenities"],
  facilities: string[],
): AmenityItem[] {
  const fromAmenities: AmenityItem[] = (amenities ?? []).map((a) => {
    if (typeof a === "string") return { name: a };
    return {
      id: a.id,
      code: a.code,
      name: a.name || a.code || "امکانات",
      description: a.description,
    };
  });

  const fromFacilities: AmenityItem[] = (facilities ?? [])
    .filter(Boolean)
    .map((name) => ({ name }));

  // ادغام بدون تکرار نام
  const seen = new Set<string>();
  const result: AmenityItem[] = [];
  for (const item of [...fromAmenities, ...fromFacilities]) {
    const key = item.name.trim();
    if (!key || seen.has(key)) continue;
    seen.add(key);
    result.push(item);
  }
  return result;
}

export function RoomAbout({
  tab,
  setTab,
  info,
}: {
  tab: RoomDetailTab;
  setTab: (t: RoomDetailTab) => void;
  info: CurrentRoomInfo;
}) {
  const amenityItems = normalizeAmenities(info.amenities, info.facilities);
  const rules = (info.accommodationRules ?? []).filter(
    (r) => typeof r === "string" && r.trim().length > 0,
  );
  const description =
    (info.description && info.description.trim()) ||
    "توضیحات بیشتری برای این اتاق ثبت نشده است.";

  const locationHint = [info.building, info.floor, info.side]
    .filter(Boolean)
    .join(" · ");

  return (
    <section className="rounded-[13px] border border-[var(--border)] bg-[var(--surface)] shadow-[var(--shadow)]">
      <div className="flex gap-6 border-b border-[var(--border)] px-[22px] max-[580px]:gap-[21px] max-[580px]:px-[15px]">
        {(
          [
            ["overview", "درباره اتاق"],
            ["facilities", "امکانات و تجهیزات"],
            ["rules", "قوانین اقامت"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            className={`relative border-0 bg-transparent py-[17px] text-xs max-[580px]:text-xs ${
              tab === id
                ? "font-semibold text-[var(--primary)] after:absolute after:bottom-[-1px] after:left-0 after:right-0 after:h-0.5 after:rounded-sm after:bg-[var(--primary)]"
                : "text-[var(--muted)]"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "rules" ? (
        <div className="p-[20px_22px] max-[580px]:p-[18px_16px]">
          <h3 className="mb-2.5 text-sm">قوانین اقامت این اتاق / بلوک</h3>
          {rules.length === 0 ? (
            <p className="m-0 text-xs leading-[2] text-[var(--muted)]">
              قانون خاصی از سمت مجموعه برای این اتاق ثبت نشده است.
            </p>
          ) : (
            <ul className="m-0 list-none space-y-2 p-0">
              {rules.map((rule, idx) => (
                <li
                  key={`${idx}-${rule.slice(0, 24)}`}
                  className="flex items-start gap-2 text-xs leading-[1.9] text-[var(--text-2)]"
                >
                  <CheckCircle2
                    size={15}
                    className="mt-0.5 shrink-0 text-[#73a38b]"
                  />
                  <span>{rule}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      ) : tab === "facilities" ? (
        <div className="p-[20px_22px] max-[580px]:p-[18px_16px]">
          <h3 className="mb-2.5 text-sm">امکانات و تجهیزات اتاق</h3>
          {amenityItems.length === 0 ? (
            <p className="m-0 text-xs leading-[2] text-[var(--muted)]">
              امکانات ثبت‌شده‌ای برای این اتاق وجود ندارد.
            </p>
          ) : (
            <div className="grid grid-cols-2 gap-x-3 gap-y-3 max-[580px]:grid-cols-1">
              {amenityItems.map((item) => {
                const Icon = resolveAmenityIcon(item.code || item.name);
                return (
                  <div
                    key={`${item.id ?? ""}-${item.name}`}
                    className="flex items-start gap-2.5 rounded-[10px] border border-[var(--border)] bg-[var(--surface-2)] p-3"
                  >
                    <span className="grid h-8 w-8 shrink-0 place-items-center rounded-[8px] bg-[color-mix(in_srgb,#699488_12%,transparent)] text-[#699488]">
                      <Icon size={16} />
                    </span>
                    <div className="min-w-0">
                      <strong className="block text-xs text-[var(--text)]">
                        {item.name}
                      </strong>
                      {item.description ? (
                        <small className="mt-0.5 block text-xs leading-[1.7] text-[var(--muted)]">
                          {item.description}
                        </small>
                      ) : null}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      ) : (
        <div className="p-[20px_22px] max-[580px]:p-[18px_16px]">
          <h3 className="mb-2.5 text-sm">درباره این اتاق</h3>
          {locationHint ? (
            <p className="mb-2 text-xs text-[var(--muted)]">{locationHint}</p>
          ) : null}
          <p className="m-0 text-xs leading-[2] text-[var(--text-2)]">
            {description}
          </p>

          {amenityItems.length > 0 ? (
            <div className="my-[23px] grid grid-cols-3 gap-x-2.5 gap-y-[18px] max-[580px]:grid-cols-2">
              {amenityItems.slice(0, 6).map((item) => {
                const Icon = resolveAmenityIcon(item.code || item.name);
                return (
                  <span
                    key={`ov-${item.id ?? ""}-${item.name}`}
                    className="flex items-center gap-[7px] text-xs text-[var(--text-2)]"
                  >
                    <Icon size={18} className="shrink-0 text-[#699488]" />
                    {item.name}
                  </span>
                );
              })}
            </div>
          ) : null}

          <div className="grid grid-cols-2 gap-4 border-t border-[var(--border)] pt-3.5 max-[580px]:grid-cols-1 max-[580px]:gap-3">
            <div>
              <h4 className="mb-1.5 flex items-center gap-1 text-xs font-semibold text-[var(--text-2)]">
                <CheckCircle2 size={15} className="text-[#73a38b]" /> خلاصه اتاق
              </h4>
              <p className="m-0 text-xs leading-[1.8] text-[var(--muted)]">
                {[
                  info.capacity > 0 ? `ظرفیت ${info.capacity} نفر` : null,
                  info.area > 0 ? `مساحت ${info.area} متر` : null,
                  info.occupiedBeds > 0
                    ? `${info.occupiedBeds} تخت اشغال‌شده`
                    : null,
                  info.availableBeds > 0
                    ? `${info.availableBeds} تخت آزاد`
                    : null,
                ]
                  .filter(Boolean)
                  .join(" · ") || "اطلاعات تکمیلی ثبت نشده است."}
              </p>
            </div>
            <div>
              <h4 className="mb-1.5 flex items-center gap-1 text-xs font-semibold text-[var(--text-2)]">
                <Eye size={15} className="text-[#bb9f77]" /> امتیاز منتشرشده
              </h4>
              <p className="m-0 text-xs leading-[1.8] text-[var(--muted)]">
                {info.ratingCount > 0
                  ? `میانگین ${info.averageRating} از ۵ بر اساس ${info.ratingCount} نظر منتشرشده`
                  : "هنوز نظر منتشرشده‌ای برای این اتاق ثبت نشده است."}
              </p>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}