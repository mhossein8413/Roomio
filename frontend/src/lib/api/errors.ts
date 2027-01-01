import axios from "axios";

const firstText = (value: unknown): string | null => {
  if (typeof value === "string") return value;
  if (value && typeof value === "object") {
    for (const item of Object.values(value)) {
      const text = firstText(item);
      if (text) return text;
    }
  }
  return null;
};

// پیام واقعی بک‌اند را جایگزین "Request failed with status code ..." می‌کند.
export function withServerMessage(error: unknown) {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data;
    if (data && typeof data === "object") {
      const message =
        firstText(data.errors) ?? firstText(data.message) ?? firstText(data.detail);
      if (message) error.message = message;
    }
  }
  return Promise.reject(error);
}
