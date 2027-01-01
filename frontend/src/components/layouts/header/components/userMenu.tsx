"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { ChevronDown, UserRound, LogOut } from "lucide-react";
import { useAuthStore } from "@/src/features/auth/contexts/authContext";
import Image from "next/image";

export default function UserMenu() {
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const router = useRouter();
  const { user, logout } = useAuthStore();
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
    <div className="relative">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        className="
          flex items-center gap-2 rounded-xl
          p-1.5 transition-colors
          hover:bg-card-secondary
        "
      >
        <span className="hidden text-sm font-medium text-foreground sm:block">
          {`${user?.first_name} ${user?.last_name}`}
        </span>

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

        <ChevronDown
          size={15}
          className="hidden text-muted-foreground sm:block"
        />
      </button>

      {open && (
        <div
          className="
            absolute left-0 top-12 z-50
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

          <div className="my-1 border-t border-border" />

          <button
            type="button"
            onClick={handleLogout}
            disabled={loading}
            className="
              flex w-full items-center gap-3 rounded-lg
              px-3 py-2.5 text-sm text-red-600
              hover:bg-red-500/10
              disabled:cursor-not-allowed disabled:opacity-50
            "
          >
            <LogOut size={17} />
            {loading ? "در حال خروج..." : "خروج از حساب"}
          </button>
        </div>
      )}
    </div>
  );
}
