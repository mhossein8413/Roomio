"use client";

import { useEffect } from "react";
import { X, MapPin, BedDouble, CalendarDays, UserRound, ExternalLink, Check, XCircle } from "lucide-react";
import type { TransferRequest } from "../types/request.types";
import RequestStatusBadge from "./requestStatusBadge";
import { requestStatusMeta } from "../utils/request.utils";

interface Props {
  request: TransferRequest | null;
  onClose: () => void;
  onCancel: (id: number) => void;
  onRespond: (id: number, accepted: boolean) => void;
  onOpenRoom: (location: TransferRequest["currentLocation"]) => void;
  saving: boolean;
  error: string;
}

export default function RequestDetailsDialog({ request, onClose, onCancel, onRespond, onOpenRoom, saving, error }: Props) {
  useEffect(() => {
    if (!request) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [request, onClose]);

  if (!request) return null;

  const canRespond = request.direction === "received" && request.status === "waiting_student";
  const canCancel = request.direction === "sent" && ["waiting_student", "pending_admin", "pending"].includes(request.status);

  return (
    <div className="fixed inset-0 z-[120] flex items-center justify-center bg-black/50 p-3 backdrop-blur-sm" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <section role="dialog" aria-modal="true" aria-labelledby="request-dialog-title" className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-border bg-card shadow-2xl">
        <header className="sticky top-0 z-10 flex items-center justify-between border-b border-border bg-card px-5 py-4">
          <div>
            <h2 id="request-dialog-title" className="font-extrabold text-foreground">جزئیات درخواست جابه‌جایی</h2>
            <p className="mt-1 text-xs text-muted-foreground">کد درخواست: #{request.id.toLocaleString("fa-IR")}</p>
          </div>
          <button type="button" onClick={onClose} aria-label="بستن" className="rounded-lg p-2 text-muted-foreground hover:bg-card-secondary"><X size={19} /></button>
        </header>

        <div className="space-y-5 p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-sm font-bold text-foreground">
              <UserRound size={17} className="text-primary" />
              {request.direction === "sent" ? "درخواست شما" : `درخواست از طرف ${request.student.name}`}
            </div>
            <RequestStatusBadge status={request.status} />
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            {[{ title: "اتاق فعلی", location: request.currentLocation }, { title: "اتاق مقصد", location: request.targetLocation }].map(({ title, location }) => (
              <div key={title} className="rounded-xl border border-border p-4">
                <p className="mb-3 text-xs font-semibold text-muted-foreground">{title}</p>
                <p className="font-bold text-foreground">{location.building}</p>
                <p className="mt-2 flex items-center gap-2 text-sm text-muted-foreground"><MapPin size={15} /> اتاق {location.roomNumber}، طبقه {location.floor}</p>
                <p className="mt-2 flex items-center gap-2 text-sm text-muted-foreground"><BedDouble size={15} /> {location.bedLabel}</p>
                <button type="button" onClick={() => onOpenRoom(location)} className="mt-3 inline-flex items-center gap-1.5 text-xs font-bold text-primary hover:underline">
                  مشاهده جزئیات اتاق <ExternalLink size={13} />
                </button>
              </div>
            ))}
          </div>

          <div className="rounded-xl bg-card-secondary p-4">
            <p className="mb-2 text-xs font-bold text-muted-foreground">توضیحات ثبت‌شده</p>
            <p className="text-sm leading-7 text-foreground">{request.description || "توضیحی ثبت نشده است."}</p>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
            <span className="flex items-center gap-1.5"><CalendarDays size={14} /> تاریخ ثبت: {request.createdAt}</span>
            <span>{request.targetBedStatus === "available" ? "مقصد: تخت خالی" : "مقصد: تخت اشغال‌شده"}</span>
          </div>

          {request.adminNote && (
            <div className="rounded-xl border border-border p-4">
              <p className="mb-1 text-xs font-bold text-foreground">یادداشت مدیریت</p>
              <p className="text-sm leading-6 text-muted-foreground">{request.adminNote}</p>
            </div>
          )}

          {request.targetStudentNote && (
            <div className="rounded-xl border border-border p-4">
              <p className="mb-1 text-xs font-bold text-foreground">یادداشت دانشجوی مقصد</p>
              <p className="text-sm leading-6 text-muted-foreground">{request.targetStudentNote}</p>
            </div>
          )}

          {error && <p role="alert" className="text-sm text-rose-600">{error}</p>}

          <p className="text-xs leading-6 text-muted-foreground">{requestStatusMeta[request.status].description}</p>

          {(canRespond || canCancel) && (
            <div className="flex flex-wrap justify-end gap-2 border-t border-border pt-4">
              {canCancel && (
                <button type="button" disabled={saving} onClick={() => onCancel(request.id)} className="disabled:opacity-50 rounded-xl border border-border px-4 py-2.5 text-sm font-semibold text-muted-foreground hover:bg-card-secondary">
                  لغو درخواست
                </button>
              )}
              {canRespond && (
                <>
                  <button type="button" disabled={saving} onClick={() => onRespond(request.id, false)} className="disabled:opacity-50 inline-flex items-center gap-2 rounded-xl border border-rose-500/30 px-4 py-2.5 text-sm font-bold text-rose-600 hover:bg-rose-500/10"><XCircle size={16} /> رد درخواست</button>
                  <button type="button" disabled={saving} onClick={() => onRespond(request.id, true)} className="disabled:opacity-50 inline-flex items-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-sm font-bold text-white hover:opacity-90"><Check size={16} /> موافقت و ارسال به مدیریت</button>
                </>
              )}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
