
"use client";

import { Building2, Layers, Filter, RefreshCw } from "lucide-react";
import FilterSelect from "./filterSelect";
import FilterToggle from "./filterToggle";

import type {
  BlockOption,
  RoomFiltersState,
} from "../types/room.types";

import { toPersianNumber } from "../utils/room.utils";

interface RoomFiltersProps {
  filters: RoomFiltersState;
  blocks: BlockOption[];

  blocksLoading: boolean;
  blocksError: string | null;
  refreshBlocks: () => void;

  updateFilter: <K extends keyof RoomFiltersState>(
    key: K,
    value: RoomFiltersState[K]
  ) => void;

  clearFilters: () => void;
  activeFilterCount: number;
  resultCount: number;
  isMobileOpen: boolean;
  onApply: () => void;
}

export default function RoomFilters({
  filters,
  blocks,
  blocksLoading,
  blocksError,
  refreshBlocks,
  updateFilter,
  clearFilters,
  activeFilterCount,
  resultCount,
  isMobileOpen,
  onApply,
}: RoomFiltersProps) {
  // ساختمان انتخاب‌شده
  const selectedBlock = blocks.find(
    (block) => block.name === filters.building
  );

  // وقتی ساختمان مشخص شده، طبقات همان ساختمان نمایش داده شوند.
  // در حالت همه ساختمان‌ها، حداکثر طبقه موجود در بلوک‌ها استفاده شود.
  const floorCount =
    filters.building === "all"
      ? Math.max(0, ...blocks.map((block) => block.floors))
      : selectedBlock?.floors ?? 0;

  const floors = Array.from(
    { length: Math.max(0, floorCount) },
    (_, index) => index + 1
  );

  return (
    <aside
      className={`${
        isMobileOpen ? "block" : "hidden"
      } w-full shrink-0 lg:block`}
    >
      <div className="overflow-hidden rounded-2xl border border-border bg-card">

        {/* Header */}
        <div className="flex items-center justify-between border-b border-border p-4">
          <div className="flex items-center gap-2">
            <Filter size={18} className="text-primary" />

            <h2 className="font-bold text-foreground">
              فیلترها
            </h2>

            {activeFilterCount > 0 && (
              <span className="flex h-5 min-w-5 items-center justify-center rounded-full bg-primary px-1 text-[10px] font-bold text-white">
                {toPersianNumber(activeFilterCount)}
              </span>
            )}
          </div>

          <button
            type="button"
            onClick={clearFilters}
            className="text-xs text-muted-foreground hover:text-primary"
          >
            پاک کردن همه
          </button>
        </div>

        <div className="space-y-5 p-4">

          {/* Buildings */}
          <div>
            {blocksLoading ? (
              <div className="space-y-2">
                <span className="flex items-center gap-2 text-xs font-semibold text-foreground">
                  <Building2 size={15} />
                  ساختمان
                </span>

                <div className="flex h-11 items-center gap-2 rounded-xl border border-border bg-background px-3 text-xs text-muted-foreground">
                  <RefreshCw size={14} className="animate-spin" />
                  در حال دریافت ساختمان‌ها...
                </div>
              </div>
            ) : blocksError ? (
              <div className="space-y-2">
                <span className="flex items-center gap-2 text-xs font-semibold text-foreground">
                  <Building2 size={15} />
                  ساختمان
                </span>

                <div className="rounded-xl border border-red-500/30 bg-red-500/5 p-3">
                  <p className="text-xs leading-6 text-red-500">
                    {blocksError}
                  </p>

                  <button
                    type="button"
                    onClick={refreshBlocks}
                    className="mt-2 flex items-center gap-2 text-xs font-semibold text-primary"
                  >
                    <RefreshCw size={13} />
                    تلاش مجدد
                  </button>
                </div>
              </div>
            ) : (
              <>
                <FilterSelect
                  label="ساختمان"
                  icon={<Building2 size={15} />}
                  value={filters.building}
                  onChange={(value) =>
                    updateFilter("building", value)
                  }
                >
                  <option value="all">
                    همه ساختمان‌ها
                  </option>

                  {blocks.map((block) => (
                    <option
                      key={block.id}
                      value={block.name}
                    >
                      {block.name}
                    </option>
                  ))}
                </FilterSelect>

                {blocks.length === 0 && (
                  <p className="mt-2 text-xs text-muted-foreground">
                    ساختمانی برای انتخاب وجود ندارد.
                  </p>
                )}
              </>
            )}
          </div>

          {/* Floors */}
          <div>
            <FilterSelect
              label="طبقه"
              icon={<Layers size={15} />}
              value={filters.floor}
              onChange={(value) =>
                updateFilter("floor", value)
              }
            >
              <option value="all">
                همه طبقات
              </option>

              {floors.map((floor) => (
                <option key={floor} value={String(floor)}>
                  طبقه {toPersianNumber(floor)}
                </option>
              ))}
            </FilterSelect>

            {filters.building !== "all" && !selectedBlock && !blocksLoading && (
              <p className="mt-2 text-xs text-muted-foreground">
                اطلاعات طبقات این ساختمان در دسترس نیست.
              </p>
            )}
          </div>

          {/* Capacity */}
          <fieldset>
            <legend className="mb-3 text-xs font-semibold text-foreground">
              ظرفیت اتاق
            </legend>

            <div className="grid grid-cols-4 gap-2">
              {Array.from(
                { length: 8 },
                (_, index) => index + 1
              ).map((capacity) => {
                const active =
                  filters.capacity === capacity;

                return (
                  <button
                    key={capacity}
                    type="button"
                    aria-pressed={active}
                    onClick={() =>
                      updateFilter(
                        "capacity",
                        active ? null : capacity
                      )
                    }
                    className={`rounded-lg border px-1 py-2 text-xs font-medium transition-colors ${
                      active
                        ? "border-primary bg-primary/10 text-primary"
                        : "border-border bg-background text-muted-foreground hover:border-primary"
                    }`}
                  >
                    {toPersianNumber(capacity)}
                  </button>
                );
              })}
            </div>

            <p className="mt-2 text-[11px] text-muted-foreground">
              حداکثر ظرفیت هر اتاق ۸ نفر است.
            </p>
          </fieldset>

          {/* Room status */}
          <fieldset>
            <legend className="mb-3 text-xs font-semibold text-foreground">
              وضعیت اتاق
            </legend>

            <div className="space-y-3">
              {[
                { value: "all", label: "همه اتاق‌ها" },
                { value: "available", label: "کاملاً خالی" },
                { value: "partial", label: "دارای تخت خالی" },
                { value: "full", label: "تکمیل ظرفیت" },
              ].map((item) => (
                <label
                  key={item.value}
                  className="flex cursor-pointer items-center gap-2 text-sm text-muted-foreground"
                >
                  <input
                    type="radio"
                    name="room-status"
                    checked={filters.status === item.value}
                    onChange={() =>
                      updateFilter(
                        "status",
                        item.value as RoomFiltersState["status"]
                      )
                    }
                    className="accent-[var(--primary)]"
                  />

                  {item.label}
                </label>
              ))}
            </div>
          </fieldset>

          {/* Other filters */}
          <div className="border-t border-border pt-2">
            <FilterToggle
              label="بالکن"
              detail="فقط اتاق‌های دارای بالکن"
              checked={filters.balcony}
              onChange={(value) =>
                updateFilter("balcony", value)
              }
            />

            <div className="border-t border-border">
              <FilterToggle
                label="سرویس اختصاصی"
                detail="سرویس داخل اتاق"
                checked={filters.privateBath}
                onChange={(value) =>
                  updateFilter("privateBath", value)
                }
              />
            </div>
          </div>
        </div>

        {/* Mobile apply */}
        <div className="border-t border-border p-4 lg:hidden">
          <button
            type="button"
            onClick={onApply}
            className="w-full rounded-xl bg-primary px-4 py-3 text-sm font-semibold text-white hover:opacity-90"
          >
            مشاهده {toPersianNumber(resultCount)} نتیجه
          </button>
        </div>
      </div>
    </aside>
  );
}
