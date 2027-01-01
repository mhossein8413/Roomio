
"use client";

import { BedDouble, Pencil, Plus, Trash2, LoaderCircle } from "lucide-react";

import type { Room } from "../types/building.types";
import {
  roomStatusClasses,
  roomStatusLabels,
} from "../utils/building.helpers";

interface RoomTableProps {
  rooms: Room[];
  totalRooms: number;
  onEdit: (room: Room) => void;
  onDelete: (room: Room) => void;
  onCreate: () => void;
  loading: boolean;
}

export default function RoomTable({
  rooms,
  totalRooms,
  onEdit,
  onDelete,
  onCreate,
  loading,
}: RoomTableProps) {
  return (
    <div className="overflow-hidden rounded-2xl border border-border bg-card">
      <div className="flex flex-col justify-between gap-3 border-b border-border p-5 sm:flex-row sm:items-center">
        <div>
          <h3 className="font-bold text-foreground">لیست اتاق‌ها</h3>
          <p className="mt-1 text-xs text-muted-foreground">
            مدیریت اتاق‌های ساختمان انتخاب‌شده
          </p>
        </div>

        <button
          type="button"
          onClick={onCreate}
          disabled={loading}
          className="inline-flex h-10 items-center justify-center gap-2 rounded-xl bg-primary px-4 text-xs font-medium text-white disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Plus size={16} />
          افزودن اتاق
        </button>
      </div>

      {loading ? (
        <div className="flex min-h-64 flex-col items-center justify-center gap-3 p-10">
          <LoaderCircle
            size={32}
            className="animate-spin text-primary"
          />
          <p className="text-sm text-muted-foreground">
            در حال دریافت اطلاعات اتاق‌ها...
          </p>
        </div>
      ) : rooms.length === 0 ? (
        <div className="p-10 text-center">
          <BedDouble
            size={34}
            className="mx-auto text-muted-foreground"
          />

          <p className="mt-3 text-sm font-medium text-foreground">
            اتاقی با این مشخصات پیدا نشد.
          </p>

          <p className="mt-1 text-xs text-muted-foreground">
            فیلترها را تغییر دهید یا اتاق جدیدی ثبت کنید.
          </p>
        </div>
      ) : (
        <>
          <div className="hidden overflow-x-auto md:block">
            <table className="w-full min-w-[760px] text-right">
              <thead>
                <tr className="bg-card-secondary/60 text-xs text-muted-foreground">
                  <th className="px-5 py-4 font-medium">شماره اتاق</th>
                  <th className="px-4 py-4 font-medium">طبقه</th>
                  <th className="px-4 py-4 font-medium">ظرفیت</th>
                  <th className="px-4 py-4 font-medium">متراژ</th>
                  <th className="px-4 py-4 font-medium">
                    ویژگی‌ها و امکانات
                  </th>
                  <th className="px-4 py-4 font-medium">وضعیت</th>
                  <th className="px-4 py-4 font-medium">عملیات</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-border">
                {rooms.map((room) => (
                  <tr
                    key={room.id}
                    className="text-sm transition-colors hover:bg-card-secondary/40"
                  >
                    <td className="px-5 py-4">
                      <div className="flex items-center gap-2 font-semibold text-foreground">
                        <BedDouble size={17} className="text-primary" />
                        {room.number}
                      </div>
                    </td>

                    <td className="px-4 py-4 text-muted-foreground">
                      طبقه {room.floor.toLocaleString("fa-IR")}
                    </td>

                    <td className="px-4 py-4 text-foreground">
                      <span className="font-semibold">
                        {room.occupied.toLocaleString("fa-IR")}
                      </span>
                      <span className="text-muted-foreground">
                        {" "}از{" "}
                        {room.capacity.toLocaleString("fa-IR")}
                      </span>
                    </td>

                    <td className="px-4 py-4 text-xs text-muted-foreground">
                      {room.area !== null &&
                      room.area !== undefined &&
                      room.area !== ""
                        ? `${
                            typeof room.area === "number"
                              ? room.area.toLocaleString("fa-IR")
                              : room.area
                          } مترمربع`
                        : "ثبت نشده"}
                    </td>

                    <td className="max-w-[240px] px-4 py-4 text-xs text-muted-foreground">
                      <div className="flex flex-wrap gap-1.5">
                        {room.balcony && (
                          <span className="rounded-full bg-primary/10 px-2 py-1 text-primary">
                            بالکن
                          </span>
                        )}

                        {room.privateBath && (
                          <span className="rounded-full bg-primary/10 px-2 py-1 text-primary">
                            سرویس اختصاصی
                          </span>
                        )}

                        {room.facilities?.map((facility) => (
                          <span
                            key={facility}
                            className="rounded-full bg-card-secondary px-2 py-1"
                          >
                            {facility}
                          </span>
                        ))}

                        {!room.balcony &&
                          !room.privateBath &&
                          !room.facilities?.length &&
                          "ثبت نشده"}
                      </div>
                    </td>

                    <td className="px-4 py-4">
                      <span
                        className={`whitespace-nowrap rounded-full px-3 py-1.5 text-xs font-medium ${roomStatusClasses[room.status]}`}
                      >
                        {roomStatusLabels[room.status]}
                      </span>
                    </td>

                    <td className="px-4 py-4">
                      <div className="flex items-center gap-1">
                        <button
                          type="button"
                          title="ویرایش اتاق"
                          aria-label={`ویرایش اتاق ${room.number}`}
                          onClick={() => onEdit(room)}
                          className="rounded-lg p-2 text-muted-foreground hover:bg-primary/10 hover:text-primary"
                        >
                          <Pencil size={16} />
                        </button>

                        <button
                          type="button"
                          title="حذف اتاق"
                          aria-label={`حذف اتاق ${room.number}`}
                          onClick={() => onDelete(room)}
                          className="rounded-lg p-2 text-muted-foreground hover:bg-red-500/10 hover:text-red-600"
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="space-y-3 p-4 md:hidden">
            {rooms.map((room) => (
              <article
                key={room.id}
                className="rounded-xl border border-border p-4"
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2 font-bold text-foreground">
                      <BedDouble size={18} className="text-primary" />
                      اتاق {room.number}
                    </div>

                    <p className="mt-2 text-xs text-muted-foreground">
                      طبقه {room.floor.toLocaleString("fa-IR")} ·{" "}
                      {room.occupied.toLocaleString("fa-IR")} از{" "}
                      {room.capacity.toLocaleString("fa-IR")} تخت
                    </p>
                  </div>

                  <span
                    className={`rounded-full px-2.5 py-1 text-[11px] font-medium ${roomStatusClasses[room.status]}`}
                  >
                    {roomStatusLabels[room.status]}
                  </span>
                </div>

                <div className="mt-3 flex flex-wrap gap-1.5 text-xs text-muted-foreground">
                  {room.area !== null &&
                    room.area !== undefined &&
                    room.area !== "" && (
                      <span className="rounded-full bg-card-secondary px-2.5 py-1">
                        {typeof room.area === "number"
                          ? room.area.toLocaleString("fa-IR")
                          : room.area}{" "}
                        مترمربع
                      </span>
                    )}

                  {room.balcony && (
                    <span className="rounded-full bg-primary/10 px-2.5 py-1 text-primary">
                      بالکن
                    </span>
                  )}

                  {room.privateBath && (
                    <span className="rounded-full bg-primary/10 px-2.5 py-1 text-primary">
                      سرویس اختصاصی
                    </span>
                  )}

                  {room.facilities?.map((facility) => (
                    <span
                      key={facility}
                      className="rounded-full bg-card-secondary px-2.5 py-1"
                    >
                      {facility}
                    </span>
                  ))}

                  {!room.area &&
                    !room.balcony &&
                    !room.privateBath &&
                    !room.facilities?.length &&
                    "اطلاعات امکانات ثبت نشده"}
                </div>

                <div className="mt-3 flex justify-end gap-2 border-t border-border pt-3">
                  <button
                    type="button"
                    onClick={() => onEdit(room)}
                    className="inline-flex items-center gap-1 rounded-lg px-3 py-2 text-xs text-primary hover:bg-primary/10"
                  >
                    <Pencil size={14} />
                    ویرایش
                  </button>

                  <button
                    type="button"
                    onClick={() => onDelete(room)}
                    className="inline-flex items-center gap-1 rounded-lg px-3 py-2 text-xs text-red-600 hover:bg-red-500/10"
                  >
                    <Trash2 size={14} />
                    حذف
                  </button>
                </div>
              </article>
            ))}
          </div>
        </>
      )}

      <div className="border-t border-border px-5 py-3 text-xs text-muted-foreground">
        نمایش {rooms.length.toLocaleString("fa-IR")} از{" "}
        {totalRooms.toLocaleString("fa-IR")} اتاق
      </div>
    </div>
  );
}