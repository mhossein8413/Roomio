
"use client";

import { useState } from "react";

import {
  ClipboardCheck,
  Sparkles,
  X,
  CheckCircle2,
} from "lucide-react";

import { useReservations } from "../hooks/useReservations";

import ReservationStats from "./reservationStats";
import ReservationFilters from "./reservationFilters";
import ReservationTable from "./reservationTable";
import ReservationDetailsDialog from "./reservationDetailsDialog";

export default function ReservationsPage() {
  const {
    filteredReservations,
    filters,
    stats,
    selectedReservation,
    notice,

    setNotice,
    updateFilters,
    openDetails,
    closeDetails,
    decideReservation,
    loading, saving, error, page, totalPages, totalCount, goToPage, refresh,
  } = useReservations();

  const [showNotice, setShowNotice] = useState(true);

  async function handleDecision(
    id: number,
    decision: "approved" | "rejected",
    reason?: string,
  ) {
    const result = await decideReservation(id, decision, reason);

    if (result) {
      setShowNotice(true);
    }

    return result;
  }

  return (
    <div className="mx-auto w-full max-w-[1600px] space-y-6">
      {/* Header */}
      <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2 text-xs font-medium text-primary">
            <ClipboardCheck size={16} />
            مدیریت خوابگاه
          </div>

          <h1 className="mt-2 text-2xl font-bold text-foreground">
            درخواست‌های رزرو اتاق
          </h1>

          <p className="mt-2 text-sm text-muted-foreground">
            درخواست‌های دانشجویان را بررسی و وضعیت رزرو اتاق‌ها را مدیریت کنید.
          </p>
        </div>

        <div className="flex items-center gap-2 rounded-xl border border-primary/20 bg-primary/5 px-4 py-3">
          <Sparkles size={19} className="text-primary" />

          <div>
            <p className="text-xs font-semibold text-primary">
              سیستم تحلیل سازگاری
            </p>

            <p className="mt-1 text-[10px] text-muted-foreground">
              آماده اتصال به هوش مصنوعی
            </p>
          </div>
        </div>
      </section>

      {/* Stats */}
      <ReservationStats stats={stats} />

      {error && <div role="alert" className="rounded-xl border border-red-500/20 bg-red-500/5 p-3 text-sm text-red-600">{error}</div>}

      {/* Reservations */}
      <section className="overflow-hidden rounded-2xl border border-border bg-card">
        <div className="flex flex-col justify-between gap-3 p-5 sm:flex-row sm:items-center">
          <div>
            <h2 className="font-bold text-foreground">
              فهرست درخواست‌ها
            </h2>

            <p className="mt-1 text-xs text-muted-foreground">
              {totalCount.toLocaleString("fa-IR")} درخواست در مجموع
            </p>
          </div>

          <span className="rounded-full bg-amber-500/10 px-3 py-1.5 text-xs font-medium text-amber-600">
            {stats.pending.toLocaleString("fa-IR")} درخواست در انتظار بررسی
          </span>
        </div>

        <ReservationFilters
          filters={filters}
          onChange={updateFilters}
        />

        <ReservationTable
          reservations={filteredReservations}
          onDetails={openDetails}
          loading={loading}
        />
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border p-4">
          <span className="text-xs text-muted-foreground">صفحه {page.toLocaleString("fa-IR")} از {totalPages.toLocaleString("fa-IR")}</span>
          <div className="flex gap-2">
            <button type="button" disabled={loading || page <= 1} onClick={() => goToPage(page - 1)} className="rounded-lg border border-border px-3 py-2 text-xs disabled:opacity-40">قبلی</button>
            <button type="button" disabled={loading || page >= totalPages} onClick={() => goToPage(page + 1)} className="rounded-lg border border-border px-3 py-2 text-xs disabled:opacity-40">بعدی</button>
            <button type="button" disabled={loading || saving} onClick={() => void refresh()} className="rounded-lg border border-border px-3 py-2 text-xs disabled:opacity-40">بروزرسانی</button>
          </div>
        </div>
      </section>

      {/* Notice */}
      {notice && showNotice && (
        <div
          role="status"
          className="fixed bottom-5 left-5 z-[120] flex max-w-[calc(100%-40px)] items-center gap-3 rounded-xl border border-border bg-card px-4 py-3 text-sm text-foreground shadow-xl"
        >
          <CheckCircle2
            size={19}
            className="shrink-0 text-emerald-600"
          />

          <span>{notice}</span>

          <button
            type="button"
            onClick={() => {
              setShowNotice(false);
              setNotice("");
            }}
            aria-label="بستن پیام"
            className="mr-2 text-muted-foreground hover:text-foreground"
          >
            <X size={16} />
          </button>
        </div>
      )}

      {/* Details Dialog */}
      {selectedReservation && (
        <ReservationDetailsDialog
          key={selectedReservation.id}
          reservation={selectedReservation}
          onClose={closeDetails}
          onDecision={handleDecision}
        />
      )}
    </div>
  );
}
