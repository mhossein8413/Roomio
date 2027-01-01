
import {
  Eye,
  CalendarDays,
  BedDouble,
  UserRound,
  Inbox,
  LoaderCircle,
} from "lucide-react";

import type { Reservation } from "../types/reservation.types";

import CompatibilityScore from "./compatibilityScore";

interface ReservationTableProps {
  reservations: Reservation[];
  onDetails: (reservation: Reservation) => void;
  loading: boolean;
}

const statusConfig = {
  pending: {
    label: "در انتظار بررسی",
    className: "bg-amber-500/10 text-amber-600",
  },
  approved: {
    label: "تأیید شده",
    className: "bg-emerald-500/10 text-emerald-600",
  },
  rejected: {
    label: "رد شده",
    className: "bg-red-500/10 text-red-600",
  },
  cancelled: {
    label: "لغو شده",
    className: "bg-muted text-muted-foreground",
  },
  completed: {
    label: "تکمیل شده",
    className: "bg-sky-500/10 text-sky-600",
  },
};

function formatDate(value: string) {
  return new Intl.DateTimeFormat("fa-IR", {
    dateStyle: "medium",
  }).format(new Date(value));
}

export default function ReservationTable({
  reservations,
  onDetails,
  loading,
}: ReservationTableProps) {

  // وضعیت دریافت اطلاعات
  if (loading) {
    return (
      <div className="flex min-h-64 flex-col items-center justify-center gap-4 p-12">
        <LoaderCircle
          size={36}
          className="animate-spin text-primary"
        />

        <p className="text-sm font-medium text-foreground">
          در حال دریافت درخواست‌ها...
        </p>

        <p className="text-xs text-muted-foreground">
          لطفاً تا دریافت اطلاعات منتظر بمانید.
        </p>
      </div>
    );
  }

  // وضعیت خالی بودن اطلاعات
  if (reservations.length === 0) {
    return (
      <div className="flex min-h-64 flex-col items-center justify-center p-12 text-center">
        <Inbox
          size={40}
          className="text-muted-foreground"
        />

        <p className="mt-4 font-semibold text-foreground">
          درخواستی پیدا نشد
        </p>

        <p className="mt-2 text-xs text-muted-foreground">
          فیلترها را تغییر دهید یا عبارت جستجو را بررسی کنید.
        </p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[850px] text-right">
        <thead>
          <tr className="bg-card-secondary/60 text-xs text-muted-foreground">
            <th className="px-5 py-4 font-medium">دانشجو</th>
            <th className="px-4 py-4 font-medium">اتاق درخواستی</th>
            <th className="px-4 py-4 font-medium">سازگاری</th>
            <th className="px-4 py-4 font-medium">تاریخ درخواست</th>
            <th className="px-4 py-4 font-medium">وضعیت</th>
            <th className="px-4 py-4 font-medium">جزئیات</th>
          </tr>
        </thead>

        <tbody className="divide-y divide-border">
          {reservations.map((reservation) => {
            const status = statusConfig[reservation.status];

            return (
              <tr
                key={reservation.id}
                className="transition-colors hover:bg-card-secondary/40"
              >
                <td className="px-5 py-4">
                  <div className="flex items-center gap-3">
                    <div className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-primary/10 text-primary">
                      <UserRound size={19} />
                    </div>

                    <div>
                      <p className="text-sm font-semibold text-foreground">
                        {reservation.student.firstName}{" "}
                        {reservation.student.lastName}
                      </p>

                      <p className="mt-1 text-[11px] text-muted-foreground">
                        {reservation.student.studentNumber}
                      </p>
                    </div>
                  </div>
                </td>

                <td className="px-4 py-4">
                  <div className="flex items-center gap-2">
                    <BedDouble
                      size={17}
                      className="text-primary"
                    />

                    <div>
                      <p className="text-sm font-medium text-foreground">
                        اتاق {reservation.room.roomNumber}
                      </p>

                      <p className="mt-1 text-[11px] text-muted-foreground">
                        {reservation.room.building}
                      </p>
                    </div>
                  </div>
                </td>

                <td className="px-4 py-4">
                  {reservation.compatibility ? (
                    <CompatibilityScore
                      score={reservation.compatibility.score}
                      level={reservation.compatibility.level}
                      size="sm"
                    />
                  ) : (
                    <span className="text-xs text-muted-foreground">
                      هنوز محاسبه نشده
                    </span>
                  )}
                </td>

                <td className="px-4 py-4">
                  <div className="flex items-center gap-2 text-xs text-muted-foreground">
                    <CalendarDays size={15} />
                    {formatDate(reservation.requestedAt)}
                  </div>
                </td>

                <td className="px-4 py-4">
                  <span
                    className={`whitespace-nowrap rounded-full px-3 py-1.5 text-[11px] font-medium ${status.className}`}
                  >
                    {status.label}
                  </span>
                </td>

                <td className="px-4 py-4">
                  <button
                    type="button"
                    onClick={() => onDetails(reservation)}
                    className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-primary transition hover:bg-primary/10"
                  >
                    <Eye size={16} />
                    مشاهده
                  </button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
