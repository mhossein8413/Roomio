import Link from "next/link";
import { toPersianNumber } from "../utils/room.utils";

interface CompatibilityProps {
  roomCompatibility?: number | null;
}

export function Compatibility({
  roomCompatibility,
}: CompatibilityProps) {
  if (roomCompatibility == null) {
    return (
      <Link
        href="/ai"
        className="
          flex shrink-0 flex-col items-center
          gap-1 rounded-xl border border-primary/20
          px-3 py-2 text-center
          text-[10px] font-semibold text-primary
          transition-colors
          hover:bg-primary hover:text-white
        "
      >
        <span className="text-[11px]">بخش هوشمند</span>
      </Link>
    );
  }

  const normalizedCompatibility = Math.min(
    100,
    Math.max(0, roomCompatibility)
  );

  const circumference = 2 * Math.PI * 21;

  return (
    <div className="flex shrink-0 flex-col items-center">
      <div className="relative flex h-12 w-12 items-center justify-center">
        <svg
          className="absolute inset-0 -rotate-90"
          viewBox="0 0 48 48"
        >
          <circle
            cx="24"
            cy="24"
            r="21"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            className="text-primary/15"
          />

          <circle
            cx="24"
            cy="24"
            r="21"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            className="text-primary"
            strokeDasharray={circumference}
            strokeDashoffset={
              circumference * (1 - normalizedCompatibility / 100)
            }
            style={{
              transition: "stroke-dashoffset 0.8s ease",
            }}
          />
        </svg>

        <span className="relative text-xs font-extrabold text-primary">
          {toPersianNumber(normalizedCompatibility)}٪
        </span>
      </div>

      <span className="mt-1 text-[10px] text-muted-foreground">
        سازگاری
      </span>
    </div>
  );
}