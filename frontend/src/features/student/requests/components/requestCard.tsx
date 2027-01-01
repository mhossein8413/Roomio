"use client";

import { ArrowDownLeft, ArrowUpLeft, BedDouble, CalendarDays, ChevronLeft } from "lucide-react";
import type { TransferRequest } from "../types/request.types";
import RequestStatusBadge from "./requestStatusBadge";

interface Props {
  request: TransferRequest;
  onOpen: (request: TransferRequest) => void;
}

export default function RequestCard({ request, onOpen }: Props) {
  const isSent = request.direction === "sent";
  const location = request.targetLocation;

  return (
    <article className="rounded-2xl border border-border bg-card p-4 transition hover:border-primary/40 sm:p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3">
          <div className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${isSent ? "bg-primary/10 text-primary" : "bg-emerald-500/10 text-emerald-600"}`}>
            {isSent ? <ArrowUpLeft size={20} /> : <ArrowDownLeft size={20} />}
          </div>
          <div className="min-w-0">
            <p className="font-bold text-foreground">
              {isSent ? "درخواست ارسالی" : "درخواست دریافتی"}
            </p>
            <p className="mt-1 truncate text-xs text-muted-foreground">
              {isSent ? `مقصد: ${location.building}، اتاق ${location.roomNumber}` : `از طرف ${request.student.name}`}
            </p>
          </div>
        </div>
        <RequestStatusBadge status={request.status} />
      </div>

      <div className="mt-4 grid gap-3 rounded-xl bg-card-secondary p-3 sm:grid-cols-2">
        <div>
          <p className="mb-1 text-[11px] text-muted-foreground">مبدأ جابه‌جایی</p>
          <p className="text-sm font-semibold text-foreground">{request.currentLocation.building}، اتاق {request.currentLocation.roomNumber}</p>
          <p className="mt-1 text-xs text-muted-foreground">{request.currentLocation.bedLabel}</p>
        </div>
        <div>
          <p className="mb-1 text-[11px] text-muted-foreground">مقصد جابه‌جایی</p>
          <p className="text-sm font-semibold text-foreground">{location.building}، اتاق {location.roomNumber}</p>
          <p className="mt-1 text-xs text-muted-foreground">{location.bedLabel}</p>
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
          <span className="inline-flex items-center gap-1.5"><CalendarDays size={14} />{request.createdAt}</span>
          <span className="inline-flex items-center gap-1.5"><BedDouble size={14} />{request.targetBedStatus === "available" ? "تخت خالی" : "تخت اشغال‌شده"}</span>
        </div>
        <button type="button" onClick={() => onOpen(request)} className="inline-flex items-center gap-1 text-sm font-bold text-primary hover:opacity-80">
          مشاهده جزئیات <ChevronLeft size={16} />
        </button>
      </div>
    </article>
  );
}
