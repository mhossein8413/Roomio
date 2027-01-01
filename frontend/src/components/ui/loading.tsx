
import { LoaderCircle } from "lucide-react";

type LoadingProps = {
  title?: string;
  description?: string;
  variant?: "page" | "section" | "inline";
  className?: string;
};

export default function Loading({
  title = "لطفاً منتظر بمانید",
  description = "در حال دریافت اطلاعات...",
  variant = "section",
  className = "",
}: LoadingProps) {
  if (variant === "inline") {
    return (
      <div className={`inline-flex items-center gap-2 text-sm text-muted-foreground ${className}`}>
        <LoaderCircle size={17} className="animate-spin text-primary" />
        <span>{title}</span>
      </div>
    );
  }

  return (
    <div
      className={`
        flex flex-col items-center justify-center gap-4
        ${variant === "page" ? "min-h-[70vh]" : "min-h-[280px]"}
        ${className}
      `}
      role="status"
      aria-live="polite"
    >
      <div className="relative grid size-16 place-items-center rounded-2xl border border-primary/15 bg-primary/5">
        <LoaderCircle
          size={30}
          strokeWidth={1.8}
          className="animate-spin text-primary"
        />

        <span className="absolute -bottom-1 -right-1 size-3 rounded-full border-2 border-background bg-primary" />
      </div>

      <div className="text-center">
        <h3 className="text-sm font-bold text-foreground">
          {title}
        </h3>

        <p className="mt-2 text-xs leading-6 text-muted-foreground">
          {description}
        </p>
      </div>
    </div>
  );
}
