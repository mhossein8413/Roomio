import type { CompatibilityLevel } from "../types/reservation.types";

interface CompatibilityScoreProps {
  score: number;
  level: CompatibilityLevel;
  size?: "sm" | "md" | "lg";
  showLabel?: boolean;
}

const config: Record<CompatibilityLevel, { label: string; color: string; bar: string; background: string }> = {
  excellent: { label: "عالی", color: "text-emerald-600", bar: "bg-emerald-500", background: "bg-emerald-500/10" },
  good: { label: "خوب", color: "text-teal-600", bar: "bg-teal-500", background: "bg-teal-500/10" },
  moderate: { label: "متوسط", color: "text-amber-600", bar: "bg-amber-500", background: "bg-amber-500/10" },
  low: { label: "پایین", color: "text-red-600", bar: "bg-red-500", background: "bg-red-500/10" },
};

export default function CompatibilityScore({ score, level, size = "md", showLabel = true }: CompatibilityScoreProps) {
  const item = config[level];
  const normalized = Math.min(100, Math.max(0, score));
  return (
    <div className={size === "sm" ? "min-w-[110px]" : `rounded-2xl p-4 ${item.background}`}>
      <div className="flex items-center justify-between gap-2">
        <span className={`${size === "sm" ? "text-xs" : "text-2xl font-bold"} ${item.color}`}>{normalized.toLocaleString("fa-IR")}٪</span>
        {showLabel && <span className={`text-xs ${item.color}`}>{item.label}</span>}
      </div>
      <div className={`mt-2 h-1.5 overflow-hidden rounded-full bg-card-secondary ${size === "sm" ? "" : "h-2"}`}>
        <div className={`h-full rounded-full ${item.bar}`} style={{ width: `${normalized}%` }} />
      </div>
    </div>
  );
}
