import { X, Sparkles, ExternalLink } from "lucide-react";
import type { AIMatch } from "../types/ai.types";
import { formatPercentFa } from "../util/ai.utils";

export default function AiMatchDetails({ item, onClose, onOpenRoom }: { item: AIMatch; onClose: () => void; onOpenRoom?: (roomId: string) => void }) {
  return <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 p-4" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
    <section role="dialog" aria-modal="true" aria-labelledby="ai-match-title" className="max-h-[85vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-border bg-card p-5 shadow-2xl sm:p-6">
      <div className="flex items-start justify-between gap-3"><div><p className="text-xs font-semibold text-primary">{item.kind === "room" ? "جزئیات اتاق پیشنهادی" : "پروفایل دانشجوی پیشنهادی"}</p><h3 id="ai-match-title" className="mt-1 text-xl font-bold text-foreground">{item.title}</h3><p className="mt-1 text-sm text-muted-foreground">{item.subtitle}</p></div><button type="button" onClick={onClose} aria-label="بستن" className="rounded-lg p-2 text-muted-foreground hover:bg-muted"><X size={19}/></button></div>
      <p className="mt-4 text-sm leading-7 text-muted-foreground">{item.description}</p>
      <dl className="mt-4 grid grid-cols-2 gap-2">{item.facts.map((fact) => <div key={fact.label} className="rounded-xl bg-muted/60 p-3"><dt className="text-xs text-muted-foreground">{fact.label}</dt><dd className="mt-1 text-sm font-semibold text-foreground">{fact.value}</dd></div>)}</dl>
      {item.kind === "room" && onOpenRoom && <button type="button" onClick={() => { onOpenRoom(item.id); onClose(); }} className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-sm font-semibold text-primary-foreground"><ExternalLink size={16}/> مشاهده اتاق در سامانه</button>}
      <div className="mt-4 flex items-center justify-between rounded-xl bg-primary/10 p-3 text-primary"><span className="flex items-center gap-2 text-sm font-medium"><Sparkles size={17}/> امتیاز سازگاری نمونه</span><strong>{formatPercentFa(item.score)}</strong></div>
    </section>
  </div>;
}
