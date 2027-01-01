import { Building2, DoorClosed, Users, Grid3x3 } from "lucide-react";

type Configuration = {
  id: string;
  label: string;
  capacity: number;
  area: number;
};

type RoomMeta = {
  number: string;
  building: string;
  floor: string;
  side: string;
  genderLabel: string;
  campus: string;
  rating: number;
  ratingCount: number;
  updatedAt: string;
};

function toPersianNumber(value: number | string): string {
  return String(value).replace(
    /\d/g,
    (digit) => "۰۱۲۳۴۵۶۷۸۹"[Number(digit)]
  );
}

export function RoomFacts({
  config,
  meta,
}: {
  config: Configuration;
  meta: RoomMeta;
}) {
  const facts = [
    { icon: Building2, label: "ساختمان", value: meta.building },
    { icon: DoorClosed, label: "موقعیت اتاق", value: `${meta.floor} · ${meta.side}` },
    { icon: Users, label: "ظرفیت", value: `${toPersianNumber(config.capacity)} نفره` },
    { icon: Grid3x3, label: "مساحت", value: `${toPersianNumber(config.area)} مترمربع` },
  ];

  return (
    <div className="my-[18px] grid grid-cols-4 rounded-[13px] border border-border bg-card px-0 py-[17px] shadow-(--shadow) max-[1020px]:grid-cols-2 max-[1020px]:gap-y-[18px]">
      {facts.map(({ icon: Icon, label, value }, i) => (
        <div
          key={label}
          className={`flex items-center gap-[11px] border-l border-border px-5 max-[1200px]:gap-2 max-[1200px]:px-[13px] max-[580px]:gap-2 max-[580px]:px-[11px] ${
            i === facts.length - 1 ? "border-l-0" : ""
          } max-[1020px]:[&:nth-child(2)]:border-l-0`}
        >
          <span className="grid h-9 w-9 shrink-0 place-items-center rounded-[10px] bg-(--surface-2) text-[#718780] max-[580px]:h-[30px] max-[580px]:w-[30px]">
            <Icon size={21} />
          </span>
          <div>
            <span className="mb-[3px] block text-xs text-(--muted)">{label}</span>
            <strong className="block text-xs font-semibold max-[580px]:text-xs">
              {value}
            </strong>
          </div>
        </div>
      ))}
    </div>
  );
}