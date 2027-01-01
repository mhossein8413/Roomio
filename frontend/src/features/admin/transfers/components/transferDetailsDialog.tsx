
"use client";

import { useState } from "react";
import { ArrowLeftRight, X } from "lucide-react";

import type {
  TransferRequest,
  TransferStatus,
} from "../types/transfer.types";

import TransferStatusBadge from "./transferStatusBadge";

interface Props {
  transfer: TransferRequest;
  onClose: () => void;
  onStatusChange: (
    id: number,
    status: TransferStatus,
    note: string
  ) => Promise<boolean>;
  saving?: boolean;
}

export default function TransferDetailsDialog({
  transfer,
  onClose,
  onStatusChange,
  saving = false,
}: Props) {
  const [note, setNote] = useState(transfer.adminNote ?? "");
  const [error, setError] = useState("");

  async function handleDecision(status: TransferStatus) {
    if (transfer.status !== "pending") return;

    if (status === "rejected" && !note.trim()) {
      setError("برای رد درخواست، دلیل تصمیم را وارد کنید.");
      return;
    }

    const ok = await onStatusChange(transfer.id, status, note.trim());
    if (ok) onClose();
  }

  return (
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center overflow-y-auto bg-black/50 p-4"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        dir="rtl"
        className="my-auto w-full max-w-2xl rounded-2xl border border-border bg-card p-6 shadow-2xl"
      >
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-bold text-foreground">
              جزئیات درخواست جابه‌جایی
            </h2>
            <p className="mt-1 text-xs text-muted-foreground">
              کد درخواست: #{transfer.id}
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="بستن"
            className="rounded-lg p-2 text-muted-foreground hover:bg-card-secondary"
          >
            <X size={20} />
          </button>
        </div>

        <div className="my-5 flex items-center justify-between rounded-xl bg-background p-4">
          <div>
            <p className="text-xs text-muted-foreground">دانشجو</p>
            <p className="mt-2 font-semibold text-foreground">
              {transfer.student.name}
            </p>
            <p className="mt-1 text-xs text-muted-foreground">
              {transfer.student.studentNumber}
            </p>
          </div>

          <TransferStatusBadge status={transfer.status} />
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {[transfer.currentRoom, transfer.targetRoom].map((room, index) => (
            <div
              key={index}
              className="rounded-xl border border-border p-4"
            >
              <p className="text-xs text-muted-foreground">
                {index === 0 ? "اتاق فعلی" : "اتاق مقصد"}
              </p>

              <p className="mt-2 text-lg font-bold text-foreground">
                {room.roomNumber}
              </p>

              <p className="mt-1 text-sm text-muted-foreground">
                {room.building}
              </p>

              <p className="mt-1 text-xs text-muted-foreground">
                طبقه {room.floor}
              </p>
            </div>
          ))}
        </div>

        <div className="my-4 flex items-center gap-2 text-sm text-primary">
          <ArrowLeftRight size={17} />
          دلیل درخواست: {transfer.reason}
        </div>

        <div className="rounded-xl bg-background p-4">
          <p className="text-sm font-semibold text-foreground">
            توضیحات دانشجو
          </p>
          <p className="mt-2 text-sm leading-7 text-muted-foreground">
            {transfer.description}
          </p>
        </div>

        <div className="mt-5">
          <label className="mb-2 block text-sm font-medium text-foreground">
            یادداشت مدیر
          </label>

          <textarea
            rows={3}
            value={note}
            onChange={(event) => setNote(event.target.value)}
            disabled={transfer.status !== "pending" || saving}
            placeholder="توضیحات مربوط به تصمیم..."
            className="w-full resize-none rounded-xl border border-border bg-background p-3 text-sm text-foreground outline-none focus:border-primary disabled:opacity-60"
          />
        </div>

        {error && (
          <p role="alert" className="mt-3 text-sm text-red-500">
            {error}
          </p>
        )}

        {transfer.status === "pending" ? (
          <div className="mt-5 flex flex-col gap-3 sm:flex-row">
            <button
              type="button"
              disabled={saving}
              onClick={() => void handleDecision("approved")}
              className="flex-1 rounded-xl bg-emerald-600 px-4 py-3 text-sm font-semibold text-white hover:opacity-90"
            >
              تأیید درخواست
            </button>

            <button
              type="button"
              disabled={saving}
              onClick={() => void handleDecision("rejected")}
              className="flex-1 rounded-xl bg-red-500 px-4 py-3 text-sm font-semibold text-white hover:opacity-90"
            >
              رد درخواست
            </button>
          </div>
        ) : (
          <div className="mt-5 flex justify-end">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-border px-5 py-2.5 text-sm text-foreground hover:bg-card-secondary"
            >
              بستن
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
