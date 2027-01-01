import { NextResponse } from "next/server";
import { FLAG_COOKIES, TOKEN_KEYS } from "@/src/lib/api/constants";

export async function POST() {
  const response = NextResponse.json(
    {
      success: true,
      message: "با موفقیت خارج شدید.",
    },
    {
      headers: {
        "Cache-Control": "no-store",
      },
    }
  );

  const secure = process.env.NODE_ENV === "production";

  for (const key of Object.values(TOKEN_KEYS)) {
    response.cookies.set(key, "", {
      httpOnly: key !== TOKEN_KEYS.role,
      secure,
      sameSite: "lax",
      path: "/",
      maxAge: 0,
    });
  }
  for (const name of Object.values(FLAG_COOKIES)) {
    response.cookies.set(name, "", {
      httpOnly: true,
      secure,
      sameSite: "lax",
      path: "/",
      maxAge: 0,
    });
  }
  return response;
}