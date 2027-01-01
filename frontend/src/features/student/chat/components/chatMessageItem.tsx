
import { CheckCheck } from "lucide-react";
import type { ChatMessage } from "../types/chat.types";
import Image from "next/image";

type ChatMessageItemProps = {
  message: ChatMessage;
};

function formatMessageTime(date: string) {
  return new Intl.DateTimeFormat("fa-IR", {
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(date));
}

function getInitials(name: string) {
  return name.trim().split(/\s+/).slice(0, 2).map(
    (part) => part[0],
  ).join("");
}

export default function ChatMessageItem({
  message,
}: ChatMessageItemProps) {
  const { sender, content, createdAt, isMine } = message;

  return (
    <article
      className={`flex w-full items-end gap-2.5 ${
        isMine ? "flex-row-reverse" : "flex-row"
      }`}
    >
      {!isMine && (
<div className="relative grid size-9 shrink-0 place-items-center overflow-hidden rounded-full bg-primary/10 text-xs font-bold text-primary">
  {sender.avatarUrl ? (
    <Image
      src={sender.avatarUrl}
      alt={sender.fullName}
      fill
      unoptimized
      sizes="36px"
      className="object-cover"
    />
  ) : (
    getInitials(sender.fullName)
  )}
</div>
      )}

      <div
        className={`flex max-w-[85%] flex-col gap-1 sm:max-w-[70%] ${
          isMine ? "items-start" : "items-end"
        }`}
      >
        {!isMine && (
          <span className="px-1 text-xs font-medium text-muted-foreground">
            {sender.fullName}
          </span>
        )}

        <div
          className={`rounded-2xl px-3.5 py-2.5 sm:px-4 ${
            isMine
              ? "rounded-br-sm bg-primary text-white"
              : "rounded-bl-sm border border-border bg-card-secondary text-foreground"
          }`}
        >
          <p className="m-0 whitespace-pre-wrap wramp-break-words text-sm leading-7">
            {content}
          </p>
        </div>

        <div className="flex items-center gap-1 px-1 text-[10px] text-muted-foreground">
          <time dateTime={createdAt}>
            {formatMessageTime(createdAt)}
          </time>

          {isMine && (
            <CheckCheck size={13} className="text-primary" />
          )}
        </div>
      </div>
    </article>
  );
}
