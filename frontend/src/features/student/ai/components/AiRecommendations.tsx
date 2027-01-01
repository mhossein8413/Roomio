"use client";

import { useState, type FormEvent, type ReactNode } from "react";
import type { AIMatch } from "../types/ai.types";
import {
  AlertCircle,
  BedDouble,
  CheckCircle2,
  ClipboardList,
  RefreshCw,
  Sparkles,
  Users,
  WandSparkles,
} from "lucide-react";
import { useAiRecommendations } from "../hook/useAiRecommendations";
import { AI_REQUEST_MAX_LENGTH, formatDateTimeFa } from "../util/ai.utils";
import AiMatchCard from "./AiMatchCard";
import AiMatchDetails from "./AiMatchDetails";

type Props = { initialRequest?: string; onOpenRoom?: (roomId: string) => void };
export default function AiRecommendations({
  initialRequest = "",
  onOpenRoom,
}: Props) {
  const {
    request,
    setRequest,
    recommendation,
    selectedMatch,
    setSelectedMatch,
    loading,
    initializing,
    error,
    errorStatus,
    generate,
    reset,
  } = useAiRecommendations(initialRequest);
  const [showGuide, setShowGuide] = useState(true);
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void generate();
  };
  return (
    <main className="mx-auto w-full max-w-7xl space-y-6 pb-8" dir="rtl">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="mb-2 inline-flex items-center gap-2 rounded-full bg-primary/10 px-3 py-1 text-xs font-semibold text-primary">
            <Sparkles size={14} /> دستیار هوشمند Roomio
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">
            پیشنهادهای هوشمند اقامت
          </h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
            ترجیحات خود را بنویسید تا گزینه‌های مناسب اتاق و هم‌اتاقی را بررسی
            کنید.
          </p>
        </div>
        {recommendation && (
          <button
            type="button"
            onClick={reset}
            className="inline-flex items-center gap-2 rounded-xl border border-border px-3 py-2 text-sm font-medium text-foreground hover:bg-muted"
          >
            <RefreshCw size={15} /> درخواست جدید
          </button>
        )}
      </header>
      {initializing ? <div className="rounded-2xl border border-border bg-card px-5 py-16 text-center"><RefreshCw size={24} className="mx-auto animate-spin text-primary"/><p className="mt-3 text-sm text-muted-foreground">در حال دریافت پیشنهادهای ذخیره‌شده...</p></div> : <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_300px]">
        <section className="min-w-0 space-y-5">
          <form
            onSubmit={submit}
            className="rounded-2xl border border-border bg-card p-4 shadow-sm sm:p-6"
          >
            <div className="flex items-center gap-3">
              <span className="grid size-11 place-items-center rounded-xl bg-primary/10 text-primary">
                <WandSparkles size={21} />
              </span>
              <div>
                <h2 className="font-bold text-foreground">
                  شرح نیازها و ترجیحات
                </h2>
                <p className="mt-1 text-xs text-muted-foreground">
                  هرچه دقیق‌تر بنویسید، مقایسه نمونه معنادارتر خواهد بود.
                </p>
              </div>
            </div>
            <label
              htmlFor="ai-request"
              className="mt-5 block text-sm font-semibold text-foreground"
            >
              چه ویژگی‌هایی برای شما مهم است؟
            </label>
            <textarea
              id="ai-request"
              value={request}
              onChange={(event) => setRequest(event.target.value)}
              minLength={5}
              maxLength={AI_REQUEST_MAX_LENGTH}
              rows={5}
              placeholder="مثلاً اتاقی آرام و نورگیر نزدیک سالن مطالعه می‌خواهم. ترجیح می‌دهم هم‌اتاقی‌ام منظم باشد و ساعت خواب نسبتاً ثابتی داشته باشد..."
              className="mt-2 min-h-36 w-full resize-y rounded-xl border border-input bg-background px-3.5 py-3 text-sm leading-7 text-foreground outline-none placeholder:text-muted-foreground focus:border-primary focus:ring-2 focus:ring-primary/15"
            />
            <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
              <span className="text-xs text-muted-foreground">
                {request.trim().length.toLocaleString("fa-IR")} از ۵ تا{" "}
                {AI_REQUEST_MAX_LENGTH.toLocaleString("fa-IR")} نویسه
              </span>
              <button
                type="submit"
                disabled={!request.trim() || loading}
                className="inline-flex min-h-10 items-center justify-center gap-2 rounded-xl bg-primary px-4 text-sm font-semibold text-primary-foreground transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {loading ? (
                  <RefreshCw size={16} className="animate-spin" />
                ) : (
                  <Sparkles size={16} />
                )}{" "}
                {loading
                  ? "در حال آماده‌سازی پیشنهادها..."
                  : recommendation
                    ? "به‌روزرسانی پیشنهادها"
                    : "دریافت پیشنهادها"}
              </button>
            </div>
            {error && (
              <p
                role="alert"
                className="mt-3 flex items-center gap-2 text-sm text-destructive"
              >
                <AlertCircle size={16} />
                {error}
                {errorStatus === 429
                  ? " (سقف مجاز ۱۰ درخواست در ساعت است.)"
                  : errorStatus === 503
                    ? " امکان تلاش مجدد بعداً وجود دارد."
                    : ""}
              </p>
            )}
          </form>
          {recommendation ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="font-bold text-foreground">نتایج پیشنهادی</h2>
                  <p className="mt-1 text-xs text-muted-foreground">
                    آخرین بررسی: {formatDateTimeFa(recommendation.generatedAt)}
                  </p>
                </div>
                <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-700 dark:text-emerald-400">
                  <CheckCircle2 size={14} /> آماده بررسی
                </span>
              </div>
              <div className="grid gap-4 xl:grid-cols-2">
                <MatchSection
                  title="اتاق‌های پیشنهادی"
                  icon={<BedDouble size={19} />}
                  items={recommendation.rooms}
                  emptyText="اتاق واجد شرایطی با تخت آزاد پیدا نشد."
                  onSelect={setSelectedMatch}
                />
                <MatchSection
                  title="هم‌اتاقی‌های پیشنهادی"
                  icon={<Users size={19} />}
                  items={recommendation.students}
                  emptyText="ساکن قابل پیشنهادی برای اتاق‌های بررسی‌شده پیدا نشد."
                  onSelect={setSelectedMatch}
                />
              </div>
              <p className="text-xs leading-6 text-muted-foreground">
                پیشنهادها تخمینی هستند و به‌معنای رزرو یا تخصیص خودکار تخت
                نیستند. برای رزرو باید فرایند عادی سامانه را انجام دهید.
              </p>
            </>
          ) : (
            <div className="rounded-2xl border border-dashed border-border bg-card/60 px-5 py-10 text-center">
              <span className="mx-auto grid size-14 place-items-center rounded-2xl bg-primary/10 text-primary">
                <Sparkles size={25} />
              </span>
              <h2 className="mt-4 font-bold text-foreground">
                هنوز پیشنهادی دریافت نکرده‌اید
              </h2>
              <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-muted-foreground">
                ترجیحات خود را وارد کنید و دکمه دریافت پیشنهادها را بزنید تا
                نمونه نتایج اتاق و هم‌اتاقی نمایش داده شود.
              </p>
            </div>
          )}
        </section>
        <aside className="rounded-2xl border border-border bg-card p-4 sm:p-5">
          <button
            type="button"
            onClick={() => setShowGuide((value) => !value)}
            className="flex w-full items-center justify-between text-right"
          >
            <span className="flex items-center gap-2 font-bold text-foreground">
              <ClipboardList size={18} className="text-primary" /> راهنمای
              استفاده
            </span>
            <span className="text-xs text-muted-foreground">
              {showGuide ? "جمع کردن" : "نمایش"}
            </span>
          </button>
          {showGuide && (
            <ol className="mt-4 space-y-4">
              {[
                {
                  title: "ترجیحات را بنویسید",
                  text: "درباره محیط اتاق، امکانات، نظم و سبک زندگی دلخواهتان توضیح دهید.",
                },
                {
                  title: "نتایج را مقایسه کنید",
                  text: "پیشنهادهای اتاق و هم‌اتاقی در دو فهرست جداگانه نمایش داده می‌شوند.",
                },
                {
                  title: "جزئیات را ببینید",
                  text: "با انتخاب هر پیشنهاد، اطلاعات تکمیلی و معیارهای نمونه را بررسی کنید.",
                },
              ].map((step, index) => (
                <li key={step.title} className="flex gap-3">
                  <span className="grid size-7 shrink-0 place-items-center rounded-lg bg-primary/10 text-xs font-bold text-primary">
                    {(index + 1).toLocaleString("fa-IR")}
                  </span>
                  <div>
                    <h3 className="text-sm font-semibold text-foreground">
                      {step.title}
                    </h3>
                    <p className="mt-1 text-xs leading-6 text-muted-foreground">
                      {step.text}
                    </p>
                  </div>
                </li>
              ))}
            </ol>
          )}
        </aside>
      </div>}
      {selectedMatch && (
        <AiMatchDetails
          item={selectedMatch}
          onClose={() => setSelectedMatch(null)}
          onOpenRoom={onOpenRoom}
        />
      )}
    </main>
  );
}

function MatchSection({
  title,
  icon,
  items,
  emptyText,
  onSelect,
}: {
  title: string;
  icon: ReactNode;
  items: AIMatch[];
  emptyText: string;
  onSelect: (item: AIMatch) => void;
}) {
  return (
    <section className="min-w-0 rounded-2xl border border-border bg-card p-4">
      <header className="mb-3 flex items-center gap-2  border-border pb-3">
        <span className="text-primary">{icon}</span>
        <h3 className="flex-1 text-sm font-bold text-foreground">{title}</h3>
        <span className="text-xs text-muted-foreground">
          {items.length.toLocaleString("fa-IR")} مورد
        </span>
      </header>
      {items.length ? (
        <div className="my-2 grid gap-3">
          {items.map((item) => (
            <AiMatchCard key={item.id} item={item} onSelect={onSelect} />
          ))}
        </div>
      ) : (
        <p className="rounded-xl bg-muted/50 px-3 py-6 text-center text-sm text-muted-foreground">
          {emptyText}
        </p>
      )}
    </section>
  );
}
