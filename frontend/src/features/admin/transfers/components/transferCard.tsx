
import { ArrowLeftRight, UserRound, CalendarDays } from "lucide-react";

import type { TransferRequest } from "../types/transfer.types";

import TransferStatusBadge from "./transferStatusBadge";

interface Props {
  transfer: TransferRequest;
  onView: (transfer: TransferRequest) => void;
}

export default function TransferCard({ transfer, onView }: Props) {
  return (
    <article className="rounded-2xl border border-border bg-card p-5 transition hover:border-primary/40">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex size-11 items-center justify-center rounded-xl bg-primary/10 text-primary">
            <UserRound size={21} />
          </div>

          <div>
            <h3 className="font-semibold text-foreground">
              {transfer.student.name}
            </h3>

            <p className="mt-1 text-xs text-muted-foreground">
              {transfer.student.studentNumber}
            </p>
          </div>
        </div>

        <TransferStatusBadge status={transfer.status} />
      </div>

      <div className="my-5 grid grid-cols-[1fr_auto_1fr] items-center gap-2 rounded-xl bg-background p-3">
        <div>
          <p className="text-xs text-muted-foreground">اتاق فعلی</p>
          <p className="mt-2 font-bold text-foreground">
            {transfer.currentRoom.roomNumber}
          </p>
          <p className="mt-1 text-xs text-muted-foreground">
            {transfer.currentRoom.building}
          </p>
        </div>

        <ArrowLeftRight size={20} className="text-primary" />

        <div className="text-left">
          <p className="text-xs text-muted-foreground">اتاق مقصد</p>
          <p className="mt-2 font-bold text-foreground">
            {transfer.targetRoom.roomNumber}
          </p>
          <p className="mt-1 text-xs text-muted-foreground">
            {transfer.targetRoom.building}
          </p>
        </div>
      </div>

      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <CalendarDays size={15} />
          {new Date(transfer.createdAt).toLocaleDateString("fa-IR")}
        </div>

        <button
          type="button"
          onClick={() => onView(transfer)}
          className="rounded-xl bg-primary/10 px-4 py-2 text-sm font-medium text-primary transition hover:bg-primary/20"
        >
          مشاهده جزئیات
        </button>
      </div>
    </article>
  );
}
