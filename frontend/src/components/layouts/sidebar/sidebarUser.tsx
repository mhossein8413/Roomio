"use client";

import { ChevronLeft, LogOut, UserRound } from "lucide-react";

import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { useAuthStore } from "@/src/features/auth/contexts/authContext";
import Image from "next/image";

const Roles = {
  ORGANIZATION_ADMIN: "مدیر سیستم",
  STUDENT: "کابر عادی",
};

export default function SidebarUser() {
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const router = useRouter();
  const { user, logout, status } = useAuthStore();
  const roleTitle: string =
    status === "authenticated" ? (Roles[user.role] ?? "") : "";
  const handleLogout = async () => {
    if (loading) return;

    setLoading(true);

    try {
      await logout();
      setOpen(false);
      router.replace("/login");
      router.refresh();
    } catch (error) {
      console.error("Logout error:", error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="border-t border-border p-3">
      <div className="relative">
        <button
          type="button"
          className="
            flex w-full items-center gap-3
            rounded-xl border border-border
            bg-card/80 p-3 text-right
            transition-colors hover:bg-card-secondary
          "
          onClick={() => setOpen(!open)}
          aria-expanded={open}
        >
          <div className="relative flex h-10 w-10 shrink-0 items-center justify-center overflow-hidden rounded-xl bg-primary/15 text-primary font-bold">
            {user?.profile_image ? (
              <Image
                src={user.profile_image}
                alt={user?.first_name ?? "User"}
                fill
                unoptimized
                sizes="40px"
                className="object-cover"
              />
            ) : (
              (user?.first_name?.charAt(0) ?? "?")
            )}
          </div>

          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold text-foreground">
              {user?.first_name} {user?.last_name}
            </p>

            <p className="truncate text-[11px] text-muted-foreground">
              {roleTitle}
            </p>
          </div>

          <ChevronLeft size={17} className="shrink-0 text-muted-foreground" />
        </button>

        {open && (
          <div
            className="
              absolute bottom-full right-0 z-50 mb-2
              w-52 rounded-xl border border-border
              bg-card p-2 shadow-xl
            "
          >
            <Link
              href={user?.role === "STUDENT" ? "/profile" : "/admin/profile"}
              onClick={() => setOpen(false)}
              className="
                flex items-center gap-3 rounded-lg
                px-3 py-2.5 text-sm text-foreground
                hover:bg-card-secondary
              "
            >
              <UserRound size={17} />
              پروفایل من
            </Link>

            <button
              type="button"
              onClick={handleLogout}
              disabled={loading}
              className="
                flex w-full items-center gap-3 rounded-lg
                px-3 py-2.5 text-sm text-foreground
                hover:bg-card-secondary
                disabled:cursor-not-allowed disabled:opacity-50
              "
            >
              <LogOut size={17} className="text-red-600" />

              {loading ? "در حال خروج..." : "خروج"}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
