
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
  type LucideIcon,
} from "lucide-react";

import type { RoomDetail } from "../types/types";
import type { RoomDetailTab } from "../types/types";

const iconMap: Record<string, LucideIcon> = {
  Wifi,
  Snowflake,
  Armchair,
  DoorClosed,
  Sun,
  BookOpen,
};

export function RoomAbout({
  room,
  tab,
  setTab,
}: {
  room: RoomDetail;
  tab: RoomDetailTab;
  setTab: (tab: RoomDetailTab) => void;
}) {
  const tabs: { id: RoomDetailTab; label: string }[] = [
    { id: "overview", label: "درباره اتاق" },
    { id: "facilities", label: "امکانات و تجهیزات" },
    { id: "rules", label: "قوانین اقامت" },
  ];

  return (
    <section className="rounded-[13px] border border-[var(--border)] bg-[var(--surface)] shadow-[var(--shadow)]">
      <div className="flex gap-6 border-b border-[var(--border)] px-[22px] max-[580px]:gap-[21px] max-[580px]:px-[15px]">
        {tabs.map(({ id, label }) => (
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

      <div className="p-[20px_22px] max-[580px]:p-[18px_16px]">
        {tab === "rules" ? (
          <>
            <h3 className="mb-3 text-sm">قوانین اقامت</h3>

            {room.accommodation_rules.length > 0 ? (
              <ul className="m-0 list-disc space-y-2 pr-5 text-xs leading-[2] text-[var(--text-2)]">
                {room.accommodation_rules.map((rule, index) => (
                  <li key={`${index}-${rule}`}>{rule}</li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-[var(--muted)]">
                قانونی برای این اتاق ثبت نشده است.
              </p>
            )}
          </>
        ) : (
          <>
            <h3 className="mb-2.5 text-sm">
              {tab === "overview" ? "درباره این اتاق" : "امکانات اتاق"}
            </h3>

            {tab === "overview" && (
              <p className="m-0 text-xs leading-[2] text-[var(--text-2)]">
                {room.description || "توضیحی برای این اتاق ثبت نشده است."}
              </p>
            )}

            {tab === "facilities" && (
              <div className="grid grid-cols-3 gap-x-2.5 gap-y-[18px] max-[580px]:grid-cols-2">
                {room.amenities.length > 0 ? (
                  room.amenities.map((amenity) => {
                    const Icon = amenity.icon
                      ? iconMap[amenity.icon] ?? Wifi
                      : Wifi;

                    return (
                      <span
                        key={amenity.id}
                        className="flex items-center gap-[7px] text-xs text-[var(--text-2)]"
                      >
                        <Icon size={18} className="text-[#699488]" />
                        {amenity.name}
                      </span>
                    );
                  })
                ) : (
                  <p className="col-span-full text-xs text-[var(--muted)]">
                    امکاناتی برای این اتاق ثبت نشده است.
                  </p>
                )}
              </div>
            )}

            {tab === "overview" && (
              <div className="mt-5 grid grid-cols-2 gap-4 border-t border-[var(--border)] pt-3.5 max-[580px]:grid-cols-1">
                <div>
                  <h4 className="mb-1.5 flex items-center gap-1 text-xs font-semibold text-[var(--text-2)]">
                    <CheckCircle2 size={15} className="text-[#73a38b]" />
                    وضعیت اتاق
                  </h4>
                  <p className="m-0 text-xs leading-[1.8] text-[var(--muted)]">
                    {room.is_under_maintenance
                      ? "این اتاق در حال تعمیر و نگهداری است."
                      : "اطلاعات وضعیت اتاق از سامانه دریافت شده است."}
                  </p>
                </div>

                <div>
                  <h4 className="mb-1.5 flex items-center gap-1 text-xs font-semibold text-[var(--text-2)]">
                    <Eye size={15} className="text-[#bb9f77]" />
                    وضعیت امکانات
                  </h4>
                  <p className="m-0 text-xs leading-[1.8] text-[var(--muted)]">
                    {room.amenities.length} امکان ثبت‌شده برای این اتاق
                  </p>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </section>
  );
}
