
import { Star, MessageSquareText } from "lucide-react";

export default function ReviewsHeader() {
  return (
    <section className="relative overflow-hidden rounded-2xl border border-[color-mix(in_srgb,var(--primary)_13%,var(--border))] bg-[linear-gradient(115deg,var(--surface-2),color-mix(in_srgb,var(--primary-soft)_52%,var(--surface)))]p-5 shadow-sm sm:p-7">
      <div
        aria-hidden
        className="pointer-events-none absolute -right-12 -top-16 size-50 rounded-full border-[28px] border-primary/5"
      />

      <div className="relative flex items-center gap-4">
        <div className="grid size-14 shrink-0 place-items-center rounded-2xl bg-primary/10 text-primary">
          <MessageSquareText size={27} />
        </div>

        <div>
          <div className="mb-1 flex items-center gap-2 text-xs font-medium text-primary">
            <Star size={14} className="fill-current" />
            تجربه و بازخورد
          </div>

          <h1 className="text-xl font-extrabold text-foreground sm:text-2xl">
            نظرات و امتیازهای من
          </h1>

          <p className="mt-2 text-xs leading-6 text-muted-foreground sm:text-sm">
            بازخوردهایی که دیگران درباره تجربه هم‌اتاقی بودن با شما ثبت کرده‌اند.
          </p>
        </div>
      </div>
    </section>
  );
}
