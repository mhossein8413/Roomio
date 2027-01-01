
export type ChatRoom = {
  id: number;
  roomNumber: string;
  buildingName: string;
};

export type ChatMember = {
  id: number;
  fullName: string;
  avatarUrl: string | null;
  isOnline: boolean;
};

export type ChatMessage = {
  id: number;
  content: string;
  createdAt: string;
  sender: {
    id: number;
    fullName: string;
    avatarUrl: string | null;
  };
  isMine: boolean;
};

export type ChatRoomInfoResponse = {
  room: ChatRoom;
  members: ChatMember[];
};

export type ChatMessagesResponse = {
  results: ChatMessage[];
  nextCursor: string | null;
};

export type SendMessagePayload = {
  content: string;
};

export type ChatSocketEvent =
  | {
      type: "message.created";
      message: ChatMessage;
    }
  | {
      type: "error";
      code: string;
      message: string;
    };

export type ChatConnectionStatus =
  | "connecting"
  | "connected"
  | "disconnected"
  | "error";
