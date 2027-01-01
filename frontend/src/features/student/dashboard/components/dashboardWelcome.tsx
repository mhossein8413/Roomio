
import { CalendarDays, ArrowLeft, Sparkles } from "lucide-react";
import Link from "next/link";

export default function DashboardWelcome({
  name,
}: {
  name: string;
}) {
  const now = new Date();

  const date = new Intl.DateTimeFormat("fa-IR", {
    dateStyle: "full",
  }).format(now);

  return (
    <section
      dir="rtl"
      className="
        relative flex flex-col items-start justify-between gap-6
        overflow-hidden rounded-2xl
        border border-border/70
        bg-[linear-gradient(115deg,var(--surface-2),color-mix(in_srgb,var(--primary-soft)_20%,var(--surface)))]
        p-5 sm:flex-row sm:items-center sm:p-7
      "
    >
      {/* Decorative glow */}
      <div className="
        pointer-events-none absolute -left-16 -top-20
        h-64 w-64 rounded-full
        bg-primary/10 blur-3xl
      " />

      <div className="relative z-10 max-w-2xl">

        {/* Date */}
        <div className="
          inline-flex items-center gap-2
          rounded-lg border border-border/60
          bg-background/70 backdrop-blur-md
          px-3 py-2
          text-xs font-medium text-muted-foreground
        ">
          <CalendarDays
            size={16}
            className="text-primary"
          />

          <time dateTime={now.toISOString()}>
            {date}
          </time>
        </div>

        {/* Subtitle */}
        <div className="
          mt-6 flex items-center gap-2
          text-sm font-medium text-primary
        ">
          <Sparkles size={17} />
          فضای اختصاصی اقامت شما
        </div>

        {/* Title */}
        <h2 className="
          mt-3 text-2xl font-extrabold
          text-foreground sm:text-3xl
        ">
          سلام، {name || "دانشجو"} 👋
        </h2>

        {/* Description */}
        <p className="
          mt-3 text-sm leading-8
          text-muted-foreground sm:text-base
        ">
          به پنل خوابگاهی‌ات خوش آمدی.
          همه چیز برای یک اقامت راحت‌تر، همین‌جاست!
        </p>
      </div>

      {/* Action */}
     <Link
  href="/current-room"
  className="
    relative z-10
    inline-flex shrink-0 items-center justify-center gap-2
    rounded-xl bg-card px-4 py-3
    text-sm font-extrabold text-foreground
    transition hover:-translate-y-1
  "
>
  مشاهده اتاق من
  <ArrowLeft size={17} />
</Link>
    </section>
  );
}
