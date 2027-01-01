
"use client";

import { useLayoutEffect, useRef } from "react";
import { ChevronUp, LoaderCircle } from "lucide-react";

import type { ChatMessage } from "../types/chat.types";
import ChatMessageItem from "./chatMessageItem";
import ChatEmptyState from "./chatEmptyState";

type ChatMessagesProps = {
  messages: ChatMessage[];
  isLoadingOlder: boolean;
  hasOlderMessages: boolean;
  onLoadOlder: () => void;
};

export default function ChatMessages({
  messages,
  isLoadingOlder,
  hasOlderMessages,
  onLoadOlder,
}: ChatMessagesProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const previousRef = useRef<{ firstId?: number; lastId?: number; height: number }>({
    height: 0,
  });
  const isNearBottomRef = useRef(true);

  const firstId = messages[0]?.id;
  const lastMessage = messages.at(-1);
  const lastId = lastMessage?.id;
  const lastIsMine = lastMessage?.isMine;

  useLayoutEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const previous = previousRef.current;

    if (lastId !== previous.lastId) {
      // فقط وقتی کاربر پایین صفحه است یا پیام خودش است اسکرول می‌کنیم.
      if (previous.lastId === undefined || lastIsMine || isNearBottomRef.current) {
        container.scrollTop = container.scrollHeight;
      }
    } else if (firstId !== previous.firstId) {
      // بعد از افزودن پیام‌های قدیمی، موقعیت دید حفظ می‌شود.
      container.scrollTop += container.scrollHeight - previous.height;
    }

    previousRef.current = { firstId, lastId, height: container.scrollHeight };
  }, [firstId, lastId, lastIsMine]);

  const handleScroll = () => {
    const container = containerRef.current;
    if (!container) return;

    isNearBottomRef.current =
      container.scrollHeight - container.scrollTop - container.clientHeight < 120;
  };

  if (messages.length === 0) {
    return <ChatEmptyState />;
  }

  return (
    <div
      ref={containerRef}
      onScroll={handleScroll}
      className="flex min-h-0 flex-1 flex-col overflow-y-auto px-3 py-5 [overflow-anchor:none] sm:px-6"
    >
      {hasOlderMessages && (
        <button
          type="button"
          onClick={onLoadOlder}
          disabled={isLoadingOlder}
          className="mx-auto mb-6 flex items-center gap-2 rounded-lg border border-border bg-card px-4 py-2 text-xs text-muted-foreground transition hover:text-primary disabled:opacity-50"
        >
          {isLoadingOlder ? (
            <LoaderCircle size={15} className="animate-spin" />
          ) : (
            <ChevronUp size={15} />
          )}

          {isLoadingOlder
            ? "در حال دریافت پیام‌ها..."
            : "مشاهده پیام‌های قدیمی‌تر"}
        </button>
      )}

      <div className="mt-auto flex flex-col gap-5">
        {messages.map((message) => (
          <ChatMessageItem
            key={message.id}
            message={message}
          />
        ))}
      </div>
    </div>
  );
}
