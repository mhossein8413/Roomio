import { useId, useState } from "react";
import type { Bed, Configuration } from "../types/types";
import "../style/visualization.css";

type Position = "back-left" | "back-right" | "front-left" | "front-right";
export type VisualUnit = { position: Position; bedIds: number[] };
const positions: Record<Position, { x: number; y: number; scale: number }> = {
  "back-left": { x: 155, y: 130, scale: 0.78 },
  "back-right": { x: 495, y: 130, scale: 0.78 },
  "front-left": { x: 35, y: 246, scale: 1 },
  "front-right": { x: 595, y: 246, scale: 1 },
};
const fa = (n: number) => n.toLocaleString("fa-IR");

export function composeUnits(config: Configuration, beds: Bed[]): VisualUnit[] {
  if (config.units) return config.units;
  const size = config.bunk ? 2 : 1;
  const order = Object.keys(positions) as Position[];
  return Array.from({ length: Math.ceil(beds.length / size) }, (_, i) => ({
    position: order[i % order.length],
    bedIds: beds.slice(i * size, (i + 1) * size).map((b) => b.id),
  }));
}

function StudentAvatar({ bed, x, y, id }: { bed: Bed; x: number; y: number; id: string }) {
  const [failed, setFailed] = useState(false);
  return (
    <g className="rv-avatar" transform={`translate(${x} ${y})`}>
      <circle r="19" fill="var(--surface)" stroke={bed.color} strokeWidth="2" />
      <clipPath id={id}>
        <circle r="16" />
      </clipPath>
      {bed.photo && !failed ? (
        <image
          href={bed.photo}
          x="-16"
          y="-16"
          width="32"
          height="32"
          clipPath={`url(#${id})`}
          onError={() => setFailed(true)}
          preserveAspectRatio="xMidYMid slice"
        />
      ) : (
        <text textAnchor="middle" y="5" fontSize="14" fill="var(--text)">
          {bed.name.slice(0, 1)}
        </text>
      )}
      <circle cx="14" cy="13" r="4.5" fill={bed.color} stroke="var(--surface)" strokeWidth="2" />
      <g className="rv-avatar-preview" pointerEvents="none">
        <rect
          x="-66"
          y="-46"
          width="132"
          height="22"
          rx="6"
          fill="white"
          stroke="var(--border)"
        />
        <text textAnchor="middle" y="-31" fontSize="10" fill="var(--text)">
          {bed.name}
        </text>
      </g>
    </g>
  );
}

function BedLayer({
  bed,
  y,
  upper,
  selected,
  onSelect,
  id,
}: {
  bed: Bed;
  y: number;
  upper: boolean;
  selected: number;
  onSelect: (bed: Bed) => void;
  id: string;
}) {
  const active = selected === bed.id && bed.status === "available";
  return (
    <g
      className={`rv-bed-layer ${active ? "rv-selected" : ""}`}
      role="button"
      tabIndex={0}
      aria-label={`تخت ${fa(bed.id)}${upper ? "، طبقه بالا" : ""}، ${bed.label}${bed.status === "occupied" ? `، مشاهده پروفایل ${bed.name}` : ""}`}
      aria-pressed={active}
      onClick={() => onSelect(bed)}
      onKeyDown={(e) => {
        if (["Enter", " "].includes(e.key)) {
          e.preventDefault();
          onSelect(bed);
        }
      }}
    >
      <title>{`تخت ${fa(bed.id)} · ${bed.status === "occupied" ? bed.name : bed.label}`}</title>
      <g transform={`translate(0 ${y})`}>
        <path
          className="rv-bed-outline"
          d="M9-5H139L169 65H-17Z"
          fill={active ? "var(--primary-soft)" : "transparent"}
          fillOpacity=".65"
          stroke={active ? "var(--primary)" : "transparent"}
          strokeWidth="2"
        />
        <path d="M-9 58H161V67H-9Z" fill={`url(#${id}-metal)`} />
        <path d="M132 0L161 58V67L132 9Z" fill="#7f908d" />
        <path d="M16 0H132L157 53H-5Z" fill="#f9f7f0" stroke="#d8d9cf" />
        <path d="M-5 53H157V60H-5Z" fill="#dedfd5" />
        <path d="M12 15H139L157 53H-5Z" fill={bed.color} fillOpacity=".74" />
        <path d="M-5 53H157V60H-5Z" fill={bed.color} fillOpacity=".82" />
        <path d="M12 15H139L143 24H8Z" fill="#ffffff" fillOpacity=".2" />
        <path d="M20 3H122L127 13H15Z" fill="#fffdf8" stroke="#e0dfd5" />
        <path d="M27 6H114" stroke="#ecebe1" strokeWidth="1.5" />
        {[28, 62, 100, 130].map((x, i) => (
          <path
            key={x}
            d={`M${x} 26q${i % 2 ? -3 : 3} 11 0 26`}
            stroke="#ffffff"
            opacity=".12"
            fill="none"
          />
        ))}
        {bed.status === "occupied" ? (
          <StudentAvatar bed={bed} x={75} y={20} id={`${id}-avatar-${bed.id}`} />
        ) : (
          <g className="rv-status-badge" transform="translate(76 37)">
            <rect
              x="-32"
              y="-10"
              width="64"
              height="21"
              rx="10"
              fill="white"
              fillOpacity=".95"
              stroke={active ? "var(--primary)" : bed.color}
              strokeWidth=".7"
            />
            <text
              textAnchor="middle"
              y="4"
              fontSize="8.5"
              fontWeight="600"
              fill={active ? "var(--primary)" : "var(--text-2)"}
            >
              {active
                ? "انتخاب شما"
                : bed.status === "available"
                  ? "قابل انتخاب"
                  : bed.status === "pending"
                    ? "رزرو شده"
                    : "غیرفعال"}
            </text>
          </g>
        )}
        <g transform="translate(161 61)">
          <rect
            x="-31"
            y="-7"
            width="30"
            height="15"
            rx="4"
            fill="white"
            stroke="var(--border)"
            strokeWidth=".5"
          />
          <text x="-16" y="3" textAnchor="middle" fontSize="8" fill="var(--text-2)">
            {fa(bed.id)}
          </text>
        </g>
      </g>
    </g>
  );
}

function BedUnit({
  unit,
  beds,
  selected,
  onSelect,
  id,
}: {
  unit: VisualUnit;
  beds: Bed[];
  selected: number;
  onSelect: (bed: Bed) => void;
  id: string;
}) {
  const occupants = unit.bedIds
    .map((bedId) => beds.find((b) => b.id === bedId))
    .filter((b): b is Bed => !!b);
  if (!occupants.length) return null;
  const bunk = occupants.length > 1;
  const position = positions[unit.position];
  return (
    <g
      className="rv-bed-unit"
      transform={`translate(${position.x} ${position.y}) scale(${position.scale})`}
      data-position={unit.position}
    >
      <ellipse
        cx="76"
        cy="198"
        rx="102"
        ry="12"
        fill="#21352c"
        opacity=".1"
        filter={`url(#${id}-shadow)`}
      />
      <path d="M14 123V99H134V125" fill="#d1d8d2" stroke="#9baaa4" strokeWidth="3" />
      <path d="M22 101V121M32 101V121M124 101V121" stroke="#adbbb5" strokeWidth="1.4" />
      <BedLayer
        bed={occupants[0]}
        y={124}
        upper={false}
        selected={selected}
        onSelect={onSelect}
        id={id}
      />
      {bunk && (
        <>
          <path d="M14 25V0H134V25" fill="#d1d8d2" stroke="#9baaa4" strokeWidth="3" />
          <path d="M22 2V23M32 2V23M124 2V23" stroke="#adbbb5" strokeWidth="1.4" />
          <BedLayer
            bed={occupants[1]}
            y={27}
            upper
            selected={selected}
            onSelect={onSelect}
            id={id}
          />
        </>
      )}
      <g pointerEvents="none" fill={`url(#${id}-metal)`} stroke="#899b94" strokeWidth=".5">
        <rect x="9" y={bunk ? -4 : 98} width="5" height={bunk ? 40 : 40} rx="1.5" />
        <rect x="132" y={bunk ? -4 : 98} width="5" height={bunk ? 40 : 40} rx="1.5" />
        <rect x="-12" y={bunk ? 66 : 166} width="5" height={bunk ? 140 : 40} rx="1.5" />
        <rect x="159" y={bunk ? 66 : 166} width="5" height={bunk ? 140 : 40} rx="1.5" />
      </g>
    </g>
  );
}

function RoomBackground({ id }: { id: string }) {
  return (
    <g aria-hidden="true">
      <path d="M0 4H800V471H0Z" fill="var(--rv-wall)" />
      <path d="M0 4L123 58V263L0 468Z" fill={`url(#${id}-left-wall)`} />
      <path d="M800 4L677 58V263L800 468Z" fill={`url(#${id}-right-wall)`} />
      <path d="M123 58H677V263H123Z" fill={`url(#${id}-back-wall)`} />
      <path d="M0 468L123 263H677L800 468Z" fill={`url(#${id}-floor)`} />
      <path d="M0 462L123 258H677L800 462" stroke="var(--rv-trim)" strokeWidth="6" fill="none" />
      {[0, 1, 2, 3, 4, 5, 6, 7, 8].map((i) => (
        <path
          key={i}
          d={`M${145 + i * 63} 265L${-90 + i * 121} 468`}
          stroke="#8a8372"
          strokeWidth=".65"
          opacity=".15"
        />
      ))}
      {[286, 318, 359, 410].map((y) => (
        <path key={y} d={`M0 ${y}H800`} stroke="#a79c85" strokeWidth=".8" opacity=".13" />
      ))}
      <path
        d="M304 84H496V205H304Z"
        fill="var(--rv-window-frame)"
        stroke="var(--rv-window-frame)"
        strokeWidth="10"
      />
      <path d="M310 90H490V199H310Z" fill={`url(#${id}-sky)`} />
      <path d="M400 90V199M310 144H490" stroke="var(--rv-window-frame)" strokeWidth="5" />
      <path d="M295 207H505V214H295Z" fill="var(--rv-trim)" />
      <path d="M321 214H482L546 391H266Z" fill="#fffae6" opacity=".13" />
      <path d="M294 79v130M506 79v130" stroke="#d0d7cb" strokeWidth="12" opacity=".6" />
      <g transform="translate(355 232)">
        <path d="M0 2H88V7H0Z" fill="#c4b699" />
        <path d="M6 7V44M82 7V44" stroke="#a99f88" strokeWidth="3" />
        <path d="M31-13H63V2H31Z" fill="#8a9b91" />
        <path d="M34-10H60V-1H34Z" fill="#b5c7bd" />
        <path d="M8-7h13v8H8Z" fill="#d6ceba" />
      </g>
      <g transform="translate(621 212)">
        <path d="M0 17h25l-4 29H5Z" fill="#c4bba8" />
        <path
          d="M12 19V-15M12 10Q-16 5-8-14Q10-15 12 10M13 1Q36-4 30-24Q12-23 13 1"
          fill="#8ba18a"
          stroke="#81997d"
          strokeWidth="1.5"
        />
      </g>
      <path d="M341 336H459L482 418H318Z" fill="#bfc8b7" opacity=".17" />
    </g>
  );
}

export default function RoomFrontView({
  config,
  beds,
  selected,
  onSelect,
  zoom,
}: {
  config: Configuration;
  beds: Bed[];
  selected: number;
  onSelect: (bed: Bed) => void;
  zoom: number;
}) {
  const id = useId().replace(/[^a-zA-Z0-9]/g, "");
  const units = composeUnits(config, beds);
  return (
    <svg
      className="rv-front-view"
      viewBox="0 0 800 500"
      aria-label={`نمای روبه‌روی اتاق ${fa(beds.length)} نفره؛ تخت‌های بالا و پایین مستقل هستند`}
      style={{ transform: `scale(${zoom})` }}
    >
      <defs>
        <linearGradient id={`${id}-metal`}>
          <stop stopColor="#d1ddd4" />
          <stop offset=".45" stopColor="#94a99c" />
          <stop offset="1" stopColor="#738a7c" />
        </linearGradient>
        <linearGradient id={`${id}-left-wall`}>
          <stop stopColor="var(--rv-wall-side)" />
          <stop offset="1" stopColor="var(--rv-wall)" />
        </linearGradient>
        <linearGradient id={`${id}-right-wall`}>
          <stop stopColor="var(--rv-wall)" />
          <stop offset="1" stopColor="var(--rv-wall-side)" />
        </linearGradient>
        <linearGradient id={`${id}-back-wall`} x2="0" y2="1">
          <stop stopColor="var(--rv-wall)" />
          <stop offset="1" stopColor="var(--rv-wall-base)" />
        </linearGradient>
        <linearGradient id={`${id}-floor`} x2=".3" y2="1">
          <stop stopColor="var(--rv-floor-back)" />
          <stop offset="1" stopColor="var(--rv-floor-front)" />
        </linearGradient>
        <linearGradient id={`${id}-sky`} x2=".2" y2="1">
          <stop stopColor="#b5d0d2" />
          <stop offset="1" stopColor="#e5eee2" />
        </linearGradient>
        <filter id={`${id}-shadow`} x="-40%" y="-70%" width="180%" height="240%">
          <feGaussianBlur stdDeviation="5" />
        </filter>
      </defs>
      <RoomBackground id={id} />
      {units.map((unit) => (
        <BedUnit
          key={unit.position}
          unit={unit}
          beds={beds}
          selected={selected}
          onSelect={onSelect}
          id={id}
        />
      ))}
    </svg>
  );
}
