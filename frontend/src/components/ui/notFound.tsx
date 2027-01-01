"use client"
import Link from "next/link";
import {
  ArrowRight,
  Home,
  SearchX,
} from "lucide-react";

type NotFoundProps = {
  title?: string;
  description?: string;
  showHomeButton?: boolean;
  backHref?: string;
  backLabel?: string;
  className?: string;
};

export default function NotFound({
  title = "صفحه موردنظر پیدا نشد!",
  description = "متأسفانه صفحه‌ای که به دنبال آن هستید وجود ندارد یا ممکن است آدرس آن تغییر کرده باشد.",
  showHomeButton = true,
  backHref = "/dashboard",
  backLabel = "بازگشت به داشبورد",
  className = "",
}: NotFoundProps) {
  return (
    <main
      className={`
        flex min-h-[65vh] flex-col items-center
        justify-center px-5 py-12 text-center
        ${className}
      `}
    >
      <div className="relative mb-7">
        <div className="grid size-28 place-items-center rounded-[32px] border border-primary/15 bg-primary/5">
          <SearchX
            size={55}
            strokeWidth={1.3}
            className="text-primary"
          />
        </div>

        <span className="absolute -left-3 -top-3 rounded-xl border border-border bg-card px-3 py-1.5 text-sm font-bold text-muted-foreground shadow-sm">
          404
        </span>
      </div>

      <span className="mb-3 text-xs font-medium text-primary">
        صفحه موردنظر در دسترس نیست
      </span>

      <h1 className="text-xl font-bold text-foreground sm:text-2xl">
        {title}
      </h1>

      <p className="mt-3 max-w-md text-sm leading-8 text-muted-foreground">
        {description}
      </p>

      <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
        {showHomeButton && (
          <Link
            href={backHref}
            className="flex items-center gap-2 rounded-xl bg-primary px-5 py-3 text-sm font-medium text-white transition hover:opacity-90"
          >
            <Home size={17} />
            {backLabel}
          </Link>
        )}

        <button
          type="button"
          onClick={() => window.history.back()}
          className="flex items-center gap-2 rounded-xl border border-border bg-card px-5 py-3 text-sm font-medium text-foreground transition hover:bg-card-secondary"
        >
          <ArrowRight size={17} />
          بازگشت به صفحه قبل
        </button>
      </div>
    </main>
  );
}
