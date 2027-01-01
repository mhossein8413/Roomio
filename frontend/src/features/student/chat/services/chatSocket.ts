
import type {
  ChatConnectionStatus,
  ChatSocketEvent,
} from "../types/chat.types";

export class ChatSocket {
  private socket: WebSocket | null = null;

  connect(
    url: string,
    onEvent: (event: ChatSocketEvent) => void,
    onStatusChange: (status: ChatConnectionStatus) => void,
  ) {
    this.disconnect();
    onStatusChange("connecting");

    try {
      this.socket = new WebSocket(url);

      this.socket.onopen = () => {
        onStatusChange("connected");
      };

      this.socket.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data) as ChatSocketEvent;
          onEvent(data);
        } catch {
          console.error("Invalid chat WebSocket event");
        }
      };

      this.socket.onclose = () => {
        onStatusChange("disconnected");
      };

      this.socket.onerror = () => {
        onStatusChange("error");
      };
    } catch {
      onStatusChange("error");
    }
  }

  disconnect() {
    if (!this.socket) return;

    this.socket.onopen = null;
    this.socket.onmessage = null;
    this.socket.onclose = null;
    this.socket.onerror = null;

    this.socket.close();
    this.socket = null;
  }
}
