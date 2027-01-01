import { NextRequest, NextResponse } from "next/server";
import { API_BASE_URL, TOKEN_KEYS } from "@/src/lib/api/constants";

const ACCESS_MAX_AGE = 60 * 15;
const REFRESH_MAX_AGE = 60 * 60 * 24 * 7;

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();

    const identity = String(body.identity ?? "").trim();
    const password = String(body.password ?? "");

    if (!identity || !password) {
      return NextResponse.json(
        { success: false, message: "اطلاعات ورود ناقص است." },
        { status: 400 }
      );
    }

    const response = await fetch(
      `${API_BASE_URL}/accounts/api/v1/login/`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify({
          ...(identity.includes("@")
            ? { email: identity }
            : { username: identity }),
          password,
        }),
        cache: "no-store",
      }
    );

    const data = await response.json();

    if (!response.ok || !data.success) {
      return NextResponse.json(
        {
          success: false,
          message: data.message ?? "ورود ناموفق بود.",
        },
        { status: response.status }
      );
    }

    if (!data.tokens?.access || !data.tokens?.refresh || !data.user) {
      return NextResponse.json(
        {
          success: false,
          message: "پاسخ سرور برای ورود معتبر نیست.",
        },
        { status: 502 }
      );
    }

    const secure = process.env.NODE_ENV === "production";

    const result = NextResponse.json(
      {
        success: true,
        message: data.message,
        user: data.user,
      },
      {
        headers: {
          "Cache-Control": "no-store",
        },
      }
    );

    result.cookies.set(TOKEN_KEYS.access, data.tokens.access, {
      httpOnly: true,
      secure,
      sameSite: "lax",
      path: "/",
      maxAge: ACCESS_MAX_AGE,
    });

    result.cookies.set(TOKEN_KEYS.refresh, data.tokens.refresh, {
      httpOnly: true,
      secure,
      sameSite: "lax",
      path: "/",
      maxAge: REFRESH_MAX_AGE,
    });

    result.cookies.set(TOKEN_KEYS.role, data.user.role, {
      httpOnly: false,
      secure,
      sameSite: "lax",
      path: "/",
      maxAge: REFRESH_MAX_AGE,
    });

    result.cookies.set(
  "roomio_must_change_password",
  String(Boolean(data.user.must_change_password)),
  {
    httpOnly: true,
    secure,
    sameSite: "lax",
    path: "/",
    maxAge: REFRESH_MAX_AGE,
  }
);

result.cookies.set(
  "roomio_must_complete_profile",
  String(Boolean(data.user.must_complete_profile)),
  {
    httpOnly: true,
    secure,
    sameSite: "lax",
    path: "/",
    maxAge: REFRESH_MAX_AGE,
  }
);

    return result;
  } catch {
    return NextResponse.json(
      {
        success: false,
        message: "ارتباط با سرور برقرار نشد.",
      },
      { status: 500 }
    );
  }
}