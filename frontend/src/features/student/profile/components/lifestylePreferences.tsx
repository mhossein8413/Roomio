import { BookOpen, Check, Cigarette, Eye, Moon, Sparkles, Star, Users, Volume2 } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import type { LifestyleData } from "../types/profile.types";

const icons: Record<string, LucideIcon> = { sleep: Moon, cleanliness: Sparkles, noise: Volume2, study: BookOpen, social: Users };

export default function LifestylePreferences({ lifestyle, description }: { lifestyle: LifestyleData; description: string }) {
  return (
    <section className="rounded-2xl border border-border bg-card p-5 shadow-sm sm:p-6">
      <div className="mb-5">
        <h2 className="text-base font-bold text-foreground">ویژگی‌های شخصیتی و سبک زندگی</h2>
        <p className="mt-1 text-xs text-muted-foreground">اطلاعات ثبت‌شده در بخش تکمیل پروفایل</p>
      </div>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        {lifestyle.preferences.map(pref => {
          const Icon = icons[pref.key] ?? Star;
          return <div key={pref.key} className="rounded-xl border border-border bg-card-secondary/40 p-4">
            <div className="mb-3 flex items-center gap-2"><Icon size={17} className="text-primary" /><h3 className="text-xs font-bold">{pref.title}</h3></div>
            <span className="inline-flex items-center gap-1 rounded-lg border border-primary/30 bg-primary/10 px-3 py-1.5 text-[11px] font-semibold text-primary"><Check size={12} />{pref.selected || "ثبت نشده"}</span>
          </div>;
        })}
        <div className="rounded-xl border border-border bg-card-secondary/40 p-4">
          <div className="mb-3 flex items-center gap-2"><Cigarette size={17} className="text-primary" /><h3 className="text-xs font-bold">وضعیت مصرف دخانیات</h3></div>
          <span className="text-[11px] font-semibold text-primary">{lifestyle.smoking || "ثبت نشده"}</span>
        </div>
        <div className="rounded-xl border border-border bg-card-secondary/40 p-4 sm:col-span-2">
          <div className="mb-3 flex items-center gap-2"><Eye size={17} className="text-primary" /><h3 className="text-xs font-bold">حساسیت‌های محیطی</h3></div>
          {lifestyle.sensitivities.length ? <div className="flex flex-wrap gap-2">{lifestyle.sensitivities.map(item => <span key={item} className="rounded-lg bg-primary/10 px-3 py-2 text-[11px] font-semibold text-primary">{item}</span>)}</div> : <p className="text-xs text-muted-foreground">موردی ثبت نشده است.</p>}
        </div>
        <div className="rounded-xl border border-border bg-card-secondary/40 p-4 sm:col-span-2">
          <div className="mb-3 flex items-center gap-2"><Star size={17} className="text-primary" /><h3 className="text-xs font-bold">توضیحات تکمیلی</h3></div>
          <p className="whitespace-pre-wrap break-words text-sm leading-7 text-foreground">{description || "توضیحاتی ثبت نشده است."}</p>
        </div>
      </div>
    </section>
  );
}
