import { Search, Sparkles, X } from "lucide-react";
import { toPersianNumber } from "../utils/room.utils";

interface SearchHeroProps {
  search: string;
  onSearchChange: (value: string) => void;
  totalRooms: number;
  totalBuildings: number;
}

export default function SearchHero({
  search,
  onSearchChange,
  totalRooms,
  totalBuildings,
}: SearchHeroProps) {
  return (
    <section
      className="
        relative overflow-hidden rounded-2xl
        border border-[color-mix(in_srgb,var(--primary)_13%,var(--border))]
        bg-[linear-gradient(115deg,var(--surface-2),color-mix(in_srgb,var(--primary-soft)_52%,var(--surface)))]
        p-4 sm:p-5 lg:p-6
      "
    >
      <div
        className="
          pointer-events-none absolute -left-16 -top-20
          h-48 w-48 rounded-full
          bg-primary/5 blur-3xl
        "
      />

      <div className="relative max-w-2xl">
        <div
          className="
            mb-3 inline-flex items-center gap-1.5
            rounded-full bg-primary/10
            px-2.5 py-1 text-[11px] font-medium text-primary
          "
        >
          <Sparkles size={13} />
          یافتن فضای مناسب برای شما
        </div>

        <h1
          className="
            text-xl font-extrabold text-foreground
            sm:text-2xl
          "
        >
          جستجوی اتاق
        </h1>

        <p
          className="
            mt-2 max-w-xl text-xs leading-6
            text-muted-foreground sm:text-sm
          "
        >
          میان اتاق‌های موجود جستجو کنید و بهترین گزینه را
          براساس نیازها و سبک زندگی خود بیابید.
        </p>
      </div>

      <div
        className="
          relative mt-4 flex h-12 items-center gap-2.5
          rounded-xl border border-border
          bg-background px-3
          transition-colors focus-within:border-primary
        "
      >
        <Search className="shrink-0 text-muted-foreground" size={18} />

        <input
          value={search}
          onChange={(event) => onSearchChange(event.target.value)}
          placeholder="شماره اتاق یا نام ساختمان را جستجو کنید..."
          className="
            h-full min-w-0 flex-1 bg-transparent
            text-xs text-foreground outline-none
            placeholder:text-muted-foreground/70 sm:text-sm
          "
        />

        {search && (
          <button
            type="button"
            onClick={() => onSearchChange("")}
            aria-label="پاک کردن جستجو"
            className="
              rounded-lg p-1.5 text-muted-foreground
              hover:bg-card-secondary
            "
          >
            <X size={15} />
          </button>
        )}

        <span
          className="
            hidden rounded-lg bg-primary px-3 py-1.5
            text-[11px] font-semibold text-white sm:block
          "
        >
          جستجو
        </span>
      </div>

      <div
        className="
          relative mt-4 flex flex-wrap items-center
          gap-x-5 gap-y-2 text-[11px] text-muted-foreground
        "
      >
        <span className="flex items-center gap-1.5">
          <strong className="text-base text-primary">
            {toPersianNumber(totalRooms)}
          </strong>
          اتاق
        </span>

        <span className="hidden h-4 w-px bg-border sm:block" />

        <span className="flex items-center gap-1.5">
          <strong className="text-base text-primary">
            {toPersianNumber(totalBuildings)}
          </strong>
          ساختمان فعال
        </span>
      </div>
    </section>
  );
}