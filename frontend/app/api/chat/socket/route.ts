import { NextResponse } from "next/server";
import { cookies } from "next/headers";
import { API_BASE_URL, TOKEN_KEYS } from "@/src/lib/api/constants";

// مرورگر کوکی httpOnly را نمی‌خواند و WebSocket هم از پراکسی /api/backend
// عبور نمی‌کند؛ بنابراین آدرس سوکت (طبق مستندات، همراه token) اینجا ساخته می‌شود.
export async function GET() {
  const headers = { "Cache-Control": "no-store" };
  const token = (await cookies()).get(TOKEN_KEYS.access)?.value;

  if (!token) {
    return NextResponse.json(
      { success: false, message: "احراز هویت لازم است." },
      { status: 401, headers },
    );
  }

  const baseUrl = (
    process.env.BACKEND_WS_URL || API_BASE_URL.replace(/^http/, "ws")
  ).replace(/\/+$/, "");

  const params = new URLSearchParams({ token, protocol: "frontend" });

  return NextResponse.json(
    { url: `${baseUrl}/ws/me/room/chat/?${params.toString()}` },
    { headers },
  );
}
