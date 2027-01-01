
"use client";

import { useState } from "react";
import { AlertCircle, RefreshCw } from "lucide-react";

import { useRoomChat } from "../hooks/useRoomChat";

import ChatHeader from "./chatHeader";
import ChatMessages from "./chatMessages";
import ChatMessageInput from "./chatMessageInput";
import ChatMembers from "./chatMembers";
import ChatLoading from "./chatLoading";

export default function ChatPage() {
  const [membersOpen, setMembersOpen] = useState(false);

  const {
    room,
    members,
    messages,
    isLoading,
    isLoadingOlder,
    isSending,
    hasOlderMessages,
    connectionStatus,
    error,
    loadOlderMessages,
    sendMessage,
  } = useRoomChat();

  if (isLoading) {
    return <ChatLoading />;
  }

  if (!room) {
    return (
      <div className="flex min-h-[400px] flex-col items-center justify-center gap-3 rounded-2xl border border-border bg-card p-6 text-center">
        <AlertCircle size={32} className="text-red-500" />

        <h2 className="text-sm font-bold text-foreground">
          امکان دریافت اطلاعات اتاق وجود ندارد
        </h2>

        <p className="max-w-sm text-xs leading-6 text-muted-foreground">
          {error ?? "لطفاً دوباره تلاش کنید یا با پشتیبانی تماس بگیرید."}
        </p>

        <button
          type="button"
          onClick={() => window.location.reload()}
          className="mt-2 flex items-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-xs font-medium text-white hover:opacity-90"
        >
          <RefreshCw size={15} />
          تلاش مجدد
        </button>
      </div>
    );
  }

  return (
    <section className="flex h-[calc(100dvh-120px)] min-h-[500px] overflow-hidden rounded-2xl border border-border bg-card shadow-sm">
      <div className="flex min-w-0 flex-1 flex-col">
        <ChatHeader
          room={room}
          memberCount={members.length}
          connectionStatus={connectionStatus}
          onMembersToggle={() => setMembersOpen(true)}
        />

        {error && (
          <div
            role="alert"
            className="flex items-center gap-2 border-b border-red-500/20 bg-red-500/5 px-4 py-2.5 text-xs text-red-600 dark:text-red-400"
          >
            <AlertCircle size={15} />
            <span>{error}</span>
          </div>
        )}

        <ChatMessages
          messages={messages}
          isLoadingOlder={isLoadingOlder}
          hasOlderMessages={hasOlderMessages}
          onLoadOlder={loadOlderMessages}
        />

        <ChatMessageInput
          isSending={isSending}
          onSend={sendMessage}
        />
      </div>

      <div className="hidden border-r border-border lg:flex">
        <ChatMembers
          members={members}
          isOpen={true}
          onClose={() => setMembersOpen(false)}
        />
      </div>

      <div className="lg:hidden">
        <ChatMembers
          members={members}
          isOpen={membersOpen}
          onClose={() => setMembersOpen(false)}
        />
      </div>
    </section>
  );
}
