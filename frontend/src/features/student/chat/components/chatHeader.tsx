
import {
  MessageCircle,
  Users,
  Wifi,
  WifiOff,
  LoaderCircle,
} from "lucide-react";

import type {
  ChatConnectionStatus,
  ChatRoom,
} from "../types/chat.types";

type ChatHeaderProps = {
  room: ChatRoom;
  memberCount: number;
  connectionStatus: ChatConnectionStatus;
  onMembersToggle: () => void;
};

const connectionConfig = {
  connecting: {
    label: "در حال اتصال",
    icon: LoaderCircle,
    className: "text-amber-600 dark:text-amber-400",
  },
  connected: {
    label: "متصل",
    icon: Wifi,
    className: "text-emerald-600 dark:text-emerald-400",
  },
  disconnected: {
    label: "قطع ارتباط",
    icon: WifiOff,
    className: "text-red-500",
  },
  error: {
    label: "خطا در اتصال",
    icon: WifiOff,
    className: "text-red-500",
  },
};

export default function ChatHeader({
  room,
  memberCount,
  connectionStatus,
  onMembersToggle,
}: ChatHeaderProps) {
  const connection = connectionConfig[connectionStatus];
  const ConnectionIcon = connection.icon;

  return (
    <header className="flex items-center justify-between gap-3 border-b border-border bg-card px-4 py-4 sm:px-6">
      <div className="flex min-w-0 items-center gap-3">
        <div className="grid size-11 shrink-0 place-items-center rounded-xl bg-primary/10 text-primary">
          <MessageCircle size={22} />
        </div>

        <div className="min-w-0">
          <h1 className="truncate text-sm font-bold text-foreground sm:text-base">
            گفت‌وگوی اعضای اتاق {room.roomNumber}
          </h1>

          <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            <span>{room.buildingName}</span>

            <span className="size-1 rounded-full bg-border" />

            <span className="flex items-center gap-1">
              <Users size={13} />
              {memberCount} عضو
            </span>
          </div>
        </div>
      </div>

      <div className="flex shrink-0 items-center gap-3">
        <span
          className={`hidden items-center gap-1.5 text-xs sm:flex ${connection.className}`}
        >
          <ConnectionIcon
            size={15}
            className={
              connectionStatus === "connecting" ? "animate-spin" : ""
            }
          />
          {connection.label}
        </span>

        <button
          type="button"
          onClick={onMembersToggle}
          className="flex size-10 items-center justify-center rounded-xl border border-border bg-card-secondary text-muted-foreground transition hover:text-primary lg:hidden"
          aria-label="نمایش اعضای اتاق"
        >
          <Users size={19} />
        </button>
      </div>
    </header>
  );
}
