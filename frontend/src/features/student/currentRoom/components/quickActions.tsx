"use client";

import Link from "next/link";
import {
  MessageCircle,
  Star,
  ArrowLeftRight,
  Calendar,
  ArrowRight,
} from "lucide-react";
import type { CurrentRoomInfo, QuickAccess } from "../types/types";
import { toPersianNumber } from "../../rooms/utils/room.utils";

export function QuickActions({
  info,
  quickAccess,
}: {
  info: CurrentRoomInfo;
  quickAccess?: QuickAccess;
}) {
  const chatEnabled = quickAccess?.chatEnabled !== false;
  const relocationEnabled = quickAccess?.relocationEnabled !== false;
  const members =
    quickAccess?.chatMembersCount != null
      ? toPersianNumber(quickAccess.chatMembersCount)
      : null;
  const unread =
    quickAccess?.unreadMessageCount != null
      ? toPersianNumber(quickAccess.unreadMessageCount)
      : null;

  const chatSubtitle = [
    members != null ? `${members} عضو` : null,
    unread != null ? `${unread} پیام جدید` : null,
  ]
    .filter(Boolean)
    .join(" · ") || "گفتگوی اتاق";

  return (
    <aside className="flex flex-col rounded-[13px] border border-border bg-[var(--surface)] p-4 shadow-[var(--shadow)] max-[1120px]:grid max-[1120px]:grid-cols-3 max-[1120px]:gap-2 max-[720px]:grid-cols-1">
      <div className="mb-1.5 flex min-h-0 items-center gap-2.5 border-b border-[var(--border)] pb-3.5 max-[1120px]:col-span-full max-[720px]:col-span-auto">
        <span className="grid h-9 w-9 place-items-center rounded-[10px] bg-[var(--primary-soft)] text-[var(--primary)]">
          <Star size={18} />
        </span>
        <div>
          <h2 className="mb-0.5 text-md">دسترسی سریع</h2>
          <p className="m-0 text-xs text-[var(--muted)]">
            کارهای مربوط به اتاق شما
          </p>
        </div>
      </div>

      {chatEnabled ? (
        <Link
          href="/chat"
          className="flex items-center gap-2.5 rounded-[10px] border-b border-[var(--border)] bg-transparent px-1.5 py-[11px] text-[var(--text)] hover:bg-[var(--surface-2)] max-[1120px]:border max-[1120px]:rounded-[10px]"
        >
          <span className="grid h-[34px] w-[34px] place-items-center rounded-[9px] bg-[var(--primary-soft)] text-[var(--primary)]">
            <MessageCircle size={19} />
          </span>
          <div className="flex-1">
            <strong className="block text-sm">گفتگوی خصوصی اتاق</strong>
            <small className="mt-[3px] block text-xs text-[var(--muted)]">
              {chatSubtitle}
            </small>
          </div>
          <ArrowRight size={15} className="text-[var(--muted)]" />
        </Link>
      ) : null}

      <button
        type="button"
        onClick={() =>
          document
            .getElementById("room-rating")
            ?.scrollIntoView({ behavior: "smooth" })
        }
        className="flex items-center gap-2.5 rounded-[10px] border-b border-[var(--border)] bg-transparent px-1.5 py-[11px] text-right text-[var(--text)] hover:bg-[var(--surface-2)] max-[1120px]:border max-[1120px]:rounded-[10px]"
      >
        <span className="grid h-[34px] w-[34px] place-items-center rounded-[9px] bg-[var(--primary-soft)] text-[var(--primary)]">
          <Star size={19} />
        </span>
        <div className="flex-1">
          <strong className="block text-sm">امتیاز به اتاق</strong>
          <small className="mt-[3px] block text-xs text-[var(--muted)]">
            تجربه اقامت خود را ثبت کنید
          </small>
        </div>
        <ArrowRight size={15} className="text-[var(--muted)]" />
      </button>

      {relocationEnabled ? (
        <Link
          href="/requests"
          className="flex items-center gap-2.5 rounded-[10px] border-b border-[var(--border)] bg-transparent px-1.5 py-[11px] text-[var(--text)] hover:bg-[var(--surface-2)] max-[1120px]:border max-[1120px]:rounded-[10px]"
        >
          <span className="grid h-[34px] w-[34px] place-items-center rounded-[9px] bg-[color-mix(in_srgb,var(--warning)_9%,transparent)] text-[var(--warning)]">
            <ArrowLeftRight size={19} />
          </span>
          <div className="flex-1">
            <strong className="block text-sm">درخواست جابجایی</strong>
            <small className="mt-[3px] block text-xs text-[var(--muted)]">
              تغییر اتاق یا تخت
            </small>
          </div>
          <ArrowRight size={15} className="text-[var(--muted)]" />
        </Link>
      ) : null}

      <div className="mt-auto flex items-center gap-2 rounded-[10px] bg-[var(--surface-2)] p-3 text-[var(--primary)] max-[1120px]:col-span-full max-[720px]:col-span-auto">
        <Calendar size={17} />
        <div className="flex-1">
          <span className="block text-xs text-[var(--muted)]">شروع اقامت</span>
          <strong className="mt-0.5 block text-[9px] text-[var(--text)]">
            {info.staySince || "—"}
          </strong>
        </div>
        {info.stayDays > 0 ? (
          <small className="text-[8px] text-[var(--text-2)]">
            {toPersianNumber(info.stayDays)} روز
          </small>
        ) : null}
      </div>
    </aside>
  );
}
