"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowLeftRight, Plus, Inbox, Send, Clock3 } from "lucide-react";
import { useRequests } from "../hooks/useRequests";
import { getRequestCounts } from "../utils/request.utils";
import { errorMessage } from "@/src/lib/shared/fetchAllPages";
import type { RequestLocation } from "../types/request.types";
import RequestCard from "./requestCard";
import RequestDetailsDialog from "./requestDetailsDialog";

export default function RequestsPage() {
  const router = useRouter();
  const {
    requests,
    activeTab,
    setActiveTab,
    filteredRequests,
    selectedRequest,
    setSelectedRequest,
    cancelRequest,
    respondToRequest,
    loading,
    saving,
    error,
    refresh,
  } = useRequests();
  const [actionError, setActionError] = useState("");

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const counts = getRequestCounts(requests);

  // پاسخ درخواست‌ها roomId ندارد؛ اتاق از فهرست اتاق‌ها پیدا می‌شود.
  const handleOpenRoom = async (location: RequestLocation) => {
    setActionError("");
    try {
      router.push(`/rooms/${location.roomId}`);
    } catch (e) {
      setActionError(errorMessage(e, "دریافت اتاق ناموفق بود."));
    }
  };

  const runAction = async (action: () => Promise<void>) => {
    setActionError("");
    try {
      await action();
      setSelectedRequest(null);
    } catch (e) {
      setActionError(errorMessage(e, "انجام عملیات ناموفق بود."));
    }
  };

  const handleCancel = (id: number) => void runAction(() => cancelRequest(id));

  const handleRespond = (id: number, accepted: boolean) =>
    void runAction(() => respondToRequest(id, accepted));

  return (
    <main className="mx-auto w-full max-w-[1500px] space-y-6 pb-8">
      <section className="relative overflow-hidden rounded-2xl border border-[color-mix(in_srgb,var(--primary)_13%,var(--border))] bg-[linear-gradient(115deg,var(--surface-2),color-mix(in_srgb,var(--primary-soft)_52%,var(--surface)))] p-5 text-white sm:p-7">
             <div
        aria-hidden
        className="pointer-events-none absolute -right-12 -top-16 size-50 rounded-full border-[28px] border-primary/5"
      />
        <div className="pointer-events-none absolute -left-12 -top-16 h-48 w-48 rounded-full bg-white/10 blur-2xl" />
        <div className="relative flex flex-col justify-between gap-5 sm:flex-row sm:items-center">
          <div>
            <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-primary/10 text-primary"><ArrowLeftRight size={22} /></div>
            <h1 className="text-xl font-extrabold sm:text-2xl text-foreground">درخواست‌های جابه‌جایی</h1>
            <p className="mt-2 max-w-xl text-sm leading-7 text-muted-foreground">درخواست‌های ارسالی و دریافتی خود را پیگیری و مدیریت کنید.</p>
          </div>
          <button type="button" onClick={() => router.push("/rooms?intent=transfer")} className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl bg-card px-4 py-3 text-sm font-extrabold text-foreground transition hover:-translate-y-1">
            <Plus size={18} /> ثبت درخواست جدید
          </button>
        </div>
      </section>

      <section className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="flex items-center gap-3 rounded-2xl border border-border bg-card p-4">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10 text-primary"><ArrowLeftRight size={19} /></span>
          <div><p className="text-xs text-muted-foreground">کل درخواست‌ها</p><p className="mt-1 text-xl font-extrabold text-foreground">{counts.all.toLocaleString("fa-IR")}</p></div>
        </div>
        <div className="flex items-center gap-3 rounded-2xl border border-border bg-card p-4">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-500/10 text-blue-600"><Send size={19} /></span>
          <div><p className="text-xs text-muted-foreground">ارسال‌شده توسط شما</p><p className="mt-1 text-xl font-extrabold text-foreground">{counts.sent.toLocaleString("fa-IR")}</p></div>
        </div>
        <div className="flex items-center gap-3 rounded-2xl border border-border bg-card p-4">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-500/10 text-emerald-600"><Inbox size={19} /></span>
          <div><p className="text-xs text-muted-foreground">دریافت‌شده از دیگران</p><p className="mt-1 text-xl font-extrabold text-foreground">{counts.received.toLocaleString("fa-IR")}</p></div>
        </div>
      </section>

      <section className="space-y-4">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-lg font-extrabold text-foreground">لیست درخواست‌ها</h2>
            <p className="mt-1 text-xs text-muted-foreground">{counts.waiting.toLocaleString("fa-IR")} درخواست در انتظار اقدام هستند.</p>
          </div>
          <div className="flex w-full rounded-xl border border-border bg-card p-1 sm:w-auto">
            {([
              { id: "all", label: "همه", count: counts.all },
              { id: "sent", label: "ارسالی", count: counts.sent },
              { id: "received", label: "دریافتی", count: counts.received },
            ] as const).map((tab) => (
              <button key={tab.id} type="button" onClick={() => setActiveTab(tab.id)} className={`flex-1 rounded-lg px-4 py-2 text-xs font-bold transition sm:flex-none ${activeTab === tab.id ? "bg-primary text-white shadow-sm" : "text-muted-foreground hover:bg-card-secondary"}`}>
                {tab.label} <span className="mr-1 opacity-75">{tab.count.toLocaleString("fa-IR")}</span>
              </button>
            ))}
          </div>
        </div>

        {error && (
          <p role="alert" className="rounded-xl border border-rose-500/30 p-3 text-sm text-rose-600">{error}</p>
        )}

        {loading ? (
          <p className="rounded-2xl border border-border bg-card px-5 py-14 text-center text-sm text-muted-foreground">در حال دریافت درخواست‌ها...</p>
        ) : filteredRequests.length ? (
          <div className="grid gap-4 xl:grid-cols-2">
            {filteredRequests.map((request) => <RequestCard key={request.id} request={request} onOpen={setSelectedRequest} />)}
          </div>
        ) : (
          <div className="rounded-2xl border border-dashed border-border bg-card px-5 py-14 text-center">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-card-secondary text-muted-foreground"><Clock3 size={24} /></div>
            <h3 className="mt-4 font-bold text-foreground">درخواستی در این بخش وجود ندارد</h3>
            <p className="mt-2 text-sm text-muted-foreground">با ثبت درخواست جدید، وضعیت آن را از همین صفحه پیگیری می‌کنید.</p>
          </div>
        )}
      </section>

      <RequestDetailsDialog
        request={selectedRequest}
        onClose={() => { setSelectedRequest(null); setActionError(""); }}
        saving={saving}
        error={actionError}
        onCancel={handleCancel}
        onRespond={handleRespond}
        onOpenRoom={handleOpenRoom}
      />
    </main>
  );
}
