import { BedDouble, Bath, ChevronLeft, PanelsTopLeft, Ruler } from "lucide-react";
import Link from "next/link";
import type { Room, RoomView } from "../types/room.types";
import { toPersianNumber } from "../utils/room.utils";
import { Compatibility } from "./compatibility";

interface RoomCardProps {
  room: Room;
  view: RoomView;
  isTransferMode?: boolean;
}

export default function RoomCard({ room, view, isTransferMode = false }: RoomCardProps) {
  const occupied = Math.max(0, room.occupied_beds);
  const available = Math.max(0, room.available_beds);
  const isList = view === "list";
  const statusLabel = room.availability_status === "available"
    ? "کاملاً خالی"
    : room.availability_status === "partial" ? "دارای تخت خالی" : "تکمیل ظرفیت";

  return (
    <article className={`overflow-hidden rounded-2xl border border-border bg-card transition-all hover:-translate-y-0.5 hover:border-primary/30 hover:shadow-lg hover:shadow-primary/5 ${isList ? "sm:flex" : ""}`}>
      <div className={`relative flex shrink-0 flex-col items-center justify-center gap-3 bg-gradient-to-br from-slate-900 to-slate-700 p-6 text-white ${isList ? "sm:w-56" : "min-h-36"}`}>
        <div className="grid grid-cols-2 gap-2 opacity-70">
          {[1, 2, 3, 4].map((item) => <span key={item} className="h-7 w-8 rounded-sm border border-white/50 bg-white/15" />)}
        </div>
        <span className="text-sm font-semibold">اتاق {toPersianNumber(room.room_number)}</span>
        <span className={`absolute left-3 top-3 rounded-lg px-2.5 py-1 text-[11px] font-semibold ${room.availability_status === "full" ? "bg-red-500/20" : "bg-emerald-500/20"}`}>{statusLabel}</span>
      </div>

      <div className="min-w-0 flex-1 p-4 sm:p-5">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="text-xs text-muted-foreground">{room.building}</p>
            <h3 className="mt-1 text-lg font-bold text-foreground">اتاق {toPersianNumber(room.room_number)}</h3>
          </div>

          <Compatibility roomCompatibility={room.aiMatching?.roomCompatibilityPercent}/>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 border-b border-border pb-4 text-xs text-muted-foreground">
          <span className="flex items-center gap-1.5"><PanelsTopLeft size={15} />طبقه {toPersianNumber(room.floor_number)}</span>
          <span className="flex items-center gap-1.5"><BedDouble size={15} />{toPersianNumber(room.capacity)} تخته</span>
          {room.area_sqm > 0 && <span className="flex items-center gap-1.5"><Ruler size={15} />{toPersianNumber(room.area_sqm)} مترمربع</span>}
          {room.privateBath && <span className="flex items-center gap-1.5"><Bath size={15} />سرویس اختصاصی</span>}
        </div>

        <div className="mt-4">
          <div className="flex items-center justify-between gap-2 text-xs">
            <span className="font-semibold text-foreground">{toPersianNumber(available)} تخت خالی</span>
            <span className="text-muted-foreground">{toPersianNumber(occupied)} از {toPersianNumber(room.capacity)} تخت اشغال</span>
          </div>
          <div className="mt-3 flex gap-1.5">
            {Array.from({ length: Math.min(room.capacity, 12) }).map((_, index) => (
              <span key={index} className={`h-2 flex-1 rounded-full ${index < occupied ? "bg-primary" : "bg-emerald-500/25"}`} />
            ))}
          </div>
        </div>

        {(room.amenities?.length > 0 || room.facilities?.length > 0) && (
          <div className="mt-4 flex flex-wrap gap-2">
            {room.amenities.map((amenity) => <span key={amenity.id} className="rounded-lg bg-card-secondary px-2 py-1.5 text-[10px] text-muted-foreground">{amenity.name}</span>)}
            {room.facilities.filter((facility) => !room.amenities.some((amenity) => amenity.name === facility)).map((facility) => <span key={facility} className="rounded-lg bg-card-secondary px-2 py-1.5 text-[10px] text-muted-foreground">{facility}</span>)}
          </div>
        )}

        <Link
          href={`/rooms/${room.id}${isTransferMode ? "?intent=transfer" : ""}`}
          className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl border border-primary/20 py-2.5 text-xs font-semibold text-primary transition-colors hover:bg-primary hover:text-white"
        >
          مشاهده جزئیات <ChevronLeft size={15} />
        </Link>
      </div>
    </article>
  );
}
