"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";

import {
  chatApi,
  getChatErrorMessage,
  getChatErrorStatus,
} from "../services/chatApi";
import { ChatSocket } from "../services/chatSocket";

import type {
  ChatConnectionStatus,
  ChatMember,
  ChatMessage,
  ChatRoom,
  ChatSocketEvent,
} from "../types/chat.types";

const PAGE_SIZE = 30;
const MAX_RECONNECT_DELAY = 30_000;

function mergeMessages(
  current: ChatMessage[],
  incoming: ChatMessage[],
): ChatMessage[] {
  const messages = new Map<number, ChatMessage>();

  for (const message of current) {
    messages.set(message.id, message);
  }

  for (const message of incoming) {
    messages.set(message.id, message);
  }

  return Array.from(messages.values()).sort(
    (a, b) =>
      new Date(a.createdAt).getTime() -
        new Date(b.createdAt).getTime() || a.id - b.id,
  );
}

export function useRoomChat() {
  const router = useRouter();

  const messagesRef = useRef<ChatMessage[]>([]);
  const isSendingRef = useRef(false);
  const isLoadingOlderRef = useRef(false);
  const hasRedirectedRef = useRef(false);

  const [room, setRoom] = useState<ChatRoom | null>(null);
  const [members, setMembers] = useState<ChatMember[]>([]);
  const [messages, setMessages] = useState<ChatMessage[]>([]);

  const [nextCursor, setNextCursor] = useState<string | null>(null);

  const [isLoading, setIsLoading] = useState(true);
  const [isLoadingOlder, setIsLoadingOlder] = useState(false);
  const [isSending, setIsSending] = useState(false);

  const [connectionStatus, setConnectionStatus] =
    useState<ChatConnectionStatus>("connecting");

  const [error, setError] = useState<string | null>(null);

  const handleError = useCallback(
    (err: unknown): string => {
      if (getChatErrorStatus(err) === 401) {
        if (!hasRedirectedRef.current) {
          hasRedirectedRef.current = true;
          router.replace("/login");
        }
      }

      return getChatErrorMessage(err);
    },
    [router],
  );

  useEffect(() => {
    messagesRef.current = messages;
  }, [messages]);

  const handleSocketEvent = useCallback(
    (event: ChatSocketEvent) => {
      switch (event.type) {
        case "message.created":
          setMessages((current) =>
            mergeMessages(current, [event.message]),
          );
          break;

        case "error":
          setError(event.message);
          break;
      }
    },
    [],
  );

  useEffect(() => {
    let isActive = true;
    let retryCount = 0;
    let retryTimer: ReturnType<typeof setTimeout> | undefined;

    const socket = new ChatSocket();

    async function syncLatest() {
      const knownIds = new Set(
        messagesRef.current.map((message) => message.id),
      );

      try {
        const response = await chatApi.getMessages(null, PAGE_SIZE);

        if (!isActive) return;

        const hasGap =
          Boolean(response.nextCursor) &&
          !response.results.some((message) =>
            knownIds.has(message.id),
          );

        if (hasGap) {
          setMessages((current) =>
            mergeMessages(
              current.filter(
                (message) => !knownIds.has(message.id),
              ),
              response.results,
            ),
          );

          setNextCursor(response.nextCursor);
        } else {
          setMessages((current) =>
            mergeMessages(current, response.results),
          );
        }

        setError(null);
      } catch (err) {
        if (isActive) {
          setError(handleError(err));
        }
      }
    }

    async function openSocket() {
      const url = await chatApi.getSocketUrl();

      if (!isActive) return;

      socket.connect(url, handleSocketEvent, (status) => {
        if (!isActive) return;

        setConnectionStatus(status);

        if (status === "connected") {
          retryCount = 0;
          void syncLatest();
        } else if (status === "disconnected") {
          scheduleReconnect();
        }
      });
    }

    function handleConnectError(err: unknown) {
      if (!isActive) return;

      const status = getChatErrorStatus(err);

      if (status === 401 || status === 403 || status === 404) {
        setError(handleError(err));
        setConnectionStatus("error");
      } else {
        setConnectionStatus("disconnected");
        scheduleReconnect();
      }
    }

    function scheduleReconnect() {
      clearTimeout(retryTimer);

      const delay = Math.min(
        1000 * 2 ** retryCount++,
        MAX_RECONNECT_DELAY,
      );

      retryTimer = setTimeout(async () => {
        try {
          const info = await chatApi.getRoomInfo();

          if (!isActive) return;

          setRoom(info.room);
          setMembers(info.members);

          await openSocket();
        } catch (err) {
          handleConnectError(err);
        }
      }, delay);
    }

    async function initialize() {
      setIsLoading(true);
      setError(null);

      try {
        const [roomResponse, messagesResponse] = await Promise.all([
          chatApi.getRoomInfo(),
          chatApi.getMessages(null, PAGE_SIZE),
        ]);

        if (!isActive) return;

        setRoom(roomResponse.room);
        setMembers(roomResponse.members);
        setMessages(messagesResponse.results);
        setNextCursor(messagesResponse.nextCursor);

        messagesRef.current = messagesResponse.results;

        void openSocket().catch(handleConnectError);
      } catch (err) {
        if (isActive) {
          setError(handleError(err));
          setConnectionStatus("error");
        }
      } finally {
        if (isActive) {
          setIsLoading(false);
        }
      }
    }

    void initialize();

    return () => {
      isActive = false;
      clearTimeout(retryTimer);
      socket.disconnect();
    };
  }, [handleSocketEvent, handleError]);

  const loadOlderMessages = useCallback(async () => {
    if (!nextCursor || isLoadingOlderRef.current) return;

    isLoadingOlderRef.current = true;
    setIsLoadingOlder(true);
    setError(null);

    try {
      const response = await chatApi.getMessages(
        nextCursor,
        PAGE_SIZE,
      );

      setMessages((current) =>
        mergeMessages(current, response.results),
      );

      setNextCursor(response.nextCursor);
    } catch (err) {
      setError(handleError(err));
    } finally {
      isLoadingOlderRef.current = false;
      setIsLoadingOlder(false);
    }
  }, [nextCursor, handleError]);

  const sendMessage = useCallback(
    async (content: string) => {
      const normalizedContent = content.trim();

      if (!normalizedContent || isSendingRef.current) {
        return false;
      }

      isSendingRef.current = true;

      setIsSending(true);
      setError(null);

      try {
        const message = await chatApi.sendMessage({
          content: normalizedContent,
        });

        setMessages((current) =>
          mergeMessages(current, [message]),
        );

        return true;
      } catch (err) {
        setError(handleError(err));
        return false;
      } finally {
        isSendingRef.current = false;
        setIsSending(false);
      }
    },
    [handleError],
  );

  return {
    room,
    members,
    messages,

    isLoading,
    isLoadingOlder,
    isSending,

    hasOlderMessages: Boolean(nextCursor),

    connectionStatus,
    error,

    loadOlderMessages,
    sendMessage,
  };
}