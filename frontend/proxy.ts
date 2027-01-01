import { NextRequest, NextResponse } from "next/server";

const ACCESS_COOKIE = "roomio_access";
const REFRESH_COOKIE = "roomio_refresh";
const ROLE_COOKIE = "roomio_role";
const PASSWORD_CHANGE_COOKIE = "roomio_must_change_password";
const PROFILE_COMPLETE_COOKIE = "roomio_must_complete_profile";

const AUTH_PATHS = ["/login"];

function isAdminPath(path: string) {
  return path === "/admin" || path.startsWith("/admin/");
}

function isStudentPath(path: string) {
  const prefixes = [
    "/dashboard",
    "/profile",
    "/rooms",
    "/current-room",
    "/chat",
    "/reviews",
    "/requests",
  ];

  return prefixes.some(
    (p) => path === p || path.startsWith(`${p}/`)
  );
}

function isChangePasswordPath(path: string) {
  return path === "/change-password" ||
    path.startsWith("/change-password/");
}

function isCompleteProfilePath(path: string) {
  return path === "/complete-profile" ||
    path.startsWith("/complete-profile/");
}

function getDashboard(role?: string) {
  return role === "ORGANIZATION_ADMIN"
    ? "/admin/dashboard"
    : "/dashboard";
}

export function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;

  const access = request.cookies.get(ACCESS_COOKIE)?.value;
  const role = request.cookies.get(ROLE_COOKIE)?.value;
  const mustChangePassword =
    request.cookies.get(PASSWORD_CHANGE_COOKIE)?.value === "true";

  const mustCompleteProfile =
    role === "STUDENT" &&
    request.cookies.get(PROFILE_COMPLETE_COOKIE)?.value === "true";

  const authenticated = Boolean(
    access || request.cookies.get(REFRESH_COOKIE)?.value
  );

  const isAuthPage = AUTH_PATHS.some(
    (p) => pathname === p || pathname.startsWith(`${p}/`)
  );

  if (!authenticated) {
    if (isAuthPage) {
      return NextResponse.next();
    }

    const url = new URL("/login", request.url);
    url.searchParams.set("next", pathname);

    return NextResponse.redirect(url);
  }

  if (mustChangePassword) {
    if (!isChangePasswordPath(pathname)) {
      return NextResponse.redirect(
        new URL("/change-password", request.url)
      );
    }

    return NextResponse.next();
  }

  if (mustCompleteProfile) {
    if (!isCompleteProfilePath(pathname)) {
      return NextResponse.redirect(
        new URL("/complete-profile", request.url)
      );
    }

    return NextResponse.next();
  }

  if (pathname === "/login") {
    return NextResponse.redirect(
      new URL(getDashboard(role), request.url)
    );
  }

  if (isChangePasswordPath(pathname)) {
    return NextResponse.redirect(
      new URL(getDashboard(role), request.url)
    );
  }

  if (isCompleteProfilePath(pathname)) {
    return NextResponse.redirect(
      new URL(getDashboard(role), request.url)
    );
  }

  if (isAdminPath(pathname) && role !== "ORGANIZATION_ADMIN") {
    return NextResponse.redirect(
      new URL("/dashboard", request.url)
    );
  }

  if (isStudentPath(pathname) && role !== "STUDENT") {
    return NextResponse.redirect(
      new URL("/admin/dashboard", request.url)
    );
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    "/((?!api|_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp)$).*)",
  ],
};
