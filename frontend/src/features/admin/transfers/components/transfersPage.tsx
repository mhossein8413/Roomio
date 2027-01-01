"use client";
import { RefreshCw, LoaderCircle } from "lucide-react";
import useTransfers from "../hooks/useTransfers";
import TransferStats from "./transferStats";
import TransferFilters from "./transferFilters";
import TransferList from "./transferList";
import TransferDetailsDialog from "./transferDetailsDialog";
export default function TransfersPage() {
  const {
    filteredTransfers,
    stats,
    search,
    setSearch,
    statusFilter,
    setStatusFilter,
    selectedTransfer,
    setSelectedTransfer,
    updateTransferStatus,
    loading,
    saving,
    error,
    refresh,
    page,
    totalPages,
    totalCount,
    goToPage,
  } = useTransfers();
  return (
    <div className="mx-auto w-full max-w-[1600px] space-y-6">
      <header>
        <span className="text-xs font-medium text-primary">
          مدیریت درخواست‌ها
        </span>
        <h1 className="mt-2 text-2xl font-bold text-foreground">
          درخواست‌های جابه‌جایی
        </h1>
        <p className="mt-2 text-sm text-muted-foreground">
          درخواست‌های تغییر اتاق دانشجویان را بررسی و مدیریت کنید.
        </p>
      </header>
      <TransferStats stats={stats} />
      <section className="overflow-hidden rounded-2xl border border-border bg-card">
        <div className="flex items-center justify-between gap-3 p-4">
          <div>
            <h2 className="font-semibold text-foreground">فهرست درخواست‌ها</h2>
            <p className="mt-1 text-xs text-muted-foreground">
              {totalCount.toLocaleString("fa-IR")} درخواست
            </p>
          </div>
          <button
            type="button"
            disabled={loading}
            onClick={() => void refresh()}
            className="flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-xs disabled:opacity-50"
          >
            <RefreshCw size={14} />
            بروزرسانی
          </button>
        </div>
        <TransferFilters
          search={search}
          statusFilter={statusFilter}
          onSearchChange={setSearch}
          onStatusChange={setStatusFilter}
        />
        {error && (
          <div
            role="alert"
            className="mx-4 mt-3 rounded-lg border border-red-500/20 bg-red-500/5 p-3 text-sm text-red-600"
          >
            {error}
          </div>
        )}
        <div className="border-t border-border p-4">
          {loading ? (
            <div className="flex min-h-64 flex-col items-center justify-center gap-4 p-12">
              <LoaderCircle size={36} className="animate-spin text-primary" />

              <p className="text-sm font-medium text-foreground">
                در حال دریافت درخواست‌ها...
              </p>

              <p className="text-xs text-muted-foreground">
                لطفاً تا دریافت اطلاعات منتظر بمانید.
              </p>
            </div>
          ) : (
            <TransferList
              transfers={filteredTransfers}
              onView={setSelectedTransfer}
            />
          )}
        </div>
        <div className="flex items-center justify-between border-t border-border p-4">
          <span className="text-xs text-muted-foreground">
            صفحه {page.toLocaleString("fa-IR")} از{" "}
            {totalPages.toLocaleString("fa-IR")}
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={loading || page <= 1}
              onClick={() => goToPage(page - 1)}
              className="rounded-lg border border-border px-3 py-2 text-xs disabled:opacity-40"
            >
              قبلی
            </button>
            <button
              type="button"
              disabled={loading || page >= totalPages}
              onClick={() => goToPage(page + 1)}
              className="rounded-lg border border-border px-3 py-2 text-xs disabled:opacity-40"
            >
              بعدی
            </button>
          </div>
        </div>
      </section>
      {selectedTransfer && (
        <TransferDetailsDialog
          transfer={selectedTransfer}
          onClose={() => setSelectedTransfer(null)}
          onStatusChange={updateTransferStatus}
          saving={saving}
        />
      )}
    </div>
  );
}
