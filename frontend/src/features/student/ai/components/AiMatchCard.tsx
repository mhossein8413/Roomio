import { ArrowLeft, BedDouble, UserRound } from "lucide-react";
import type { AIMatch } from "../types/ai.types";
import { formatPercentFa } from "../util/ai.utils";

type Props = { item: AIMatch; onSelect: (item: AIMatch) => void };
export default function AiMatchCard({ item, onSelect }: Props) {
  const isRoom = item.kind === "room";
  return (
    <button
      type="button"
      onClick={() => onSelect(item)}
      className="group w-full rounded-xl border border-border bg-card p-3 text-right transition hover:border-primary/50 hover:bg-muted/30 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
    >
      <div className="flex items-start gap-3">
        <span className="grid size-11 shrink-0 place-items-center rounded-xl bg-primary/10 text-primary">
          {isRoom ? (
            <BedDouble size={21} />
          ) : (
            item.initials || <UserRound size={21} />
          )}
        </span>
        <span className="min-w-0 flex-1">
          <span className="flex flex-wrap items-center justify-between gap-2">
            <strong className="text-sm font-bold text-foreground">
              {item.title}
            </strong>
            <span className="rounded-lg bg-primary/10 px-2 py-1 text-xs font-bold text-primary">
              {formatPercentFa(item.score)} سازگاری
            </span>
          </span>
          <span className="mt-1 block text-xs text-muted-foreground">
            {item.subtitle}
          </span>
        </span>
        <ArrowLeft
          size={16}
          className="mt-1 shrink-0 text-muted-foreground transition group-hover:-translate-x-0.5"
        />
      </div>
      <span className="mt-3 flex flex-wrap gap-1.5">
        {item.traits.map((trait) => (
          <span
            key={trait}
            className="rounded-md bg-muted px-2 py-1 text-[11px] text-muted-foreground"
          >
            {trait}
          </span>
        ))}
      </span>
    </button>
  );
}
