
"use client";

import { useState, type KeyboardEvent } from "react";
import { LoaderCircle, Send } from "lucide-react";

type ChatMessageInputProps = {
  isSending: boolean;
  disabled?: boolean;
  onSend: (content: string) => Promise<boolean>;
};

export default function ChatMessageInput({
  isSending,
  disabled = false,
  onSend,
}: ChatMessageInputProps) {
  const [content, setContent] = useState("");

  const handleSend = async () => {
    const message = content.trim();

    if (!message || isSending || disabled) return;

    const success = await onSend(message);

    if (success) {
      // متنی که کاربر هنگام ارسال تایپ کرده پاک نمی‌شود.
      setContent((current) => (current.trim() === message ? "" : current));
    }
  };

  const handleKeyDown = (
    event: KeyboardEvent<HTMLTextAreaElement>,
  ) => {
    if (
      event.key === "Enter" &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      event.preventDefault();
      void handleSend();
    }
  };

  return (
    <div className="border-t border-border bg-card p-3 sm:px-5 sm:py-4">
      <div className="flex items-end gap-2 rounded-2xl border border-border bg-card-secondary p-2 transition focus-within:border-primary/50">
        <textarea
          value={content}
          onChange={(event) => setContent(event.target.value)}
          onKeyDown={handleKeyDown}
          disabled={disabled}
          placeholder="پیام خود را برای اعضای اتاق بنویسید..."
          rows={1}
          maxLength={2000}
          className="max-h-32 min-h-10 flex-1 resize-none bg-transparent px-2 py-2 text-sm leading-6 text-foreground outline-none placeholder:text-muted-foreground disabled:cursor-not-allowed"
          aria-label="متن پیام"
        />

        <button
          type="button"
          onClick={() => void handleSend()}
          disabled={!content.trim() || isSending || disabled}
          className="grid size-10 shrink-0 place-items-center rounded-xl bg-primary text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
          aria-label="ارسال پیام"
        >
          {isSending ? (
            <LoaderCircle size={19} className="animate-spin" />
          ) : (
            <Send size={18} />
          )}
        </button>
      </div>

      <div className="mt-2 flex items-center justify-between px-1 text-[10px] text-muted-foreground">
        <span>Enter برای ارسال · Shift + Enter برای خط جدید</span>
        <span>{content.length}/2000</span>
      </div>
    </div>
  );
}
