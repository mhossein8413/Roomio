"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

import { useAuthStore } from "@/src/features/auth/contexts/authContext";
import Loading from "@/src/components/ui/loading";

// صفحه‌ها فقط وقتی ساخته می‌شوند که اطلاعات کاربر و سازمان آماده باشد.
export default function AuthGate({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const status = useAuthStore((state) => state.status);
  const initialize = useAuthStore((state) => state.initialize);

  useEffect(() => {
    if (status === "unauthenticated") router.replace("/login");
  }, [status, router]);

  if (status === "error") {
    return (
      <div className="flex h-dvh flex-col items-center justify-center gap-4 text-foreground">
        <p>ارتباط با سرور برقرار نشد.</p>
        <button
          type="button"
          onClick={() => void initialize()}
          className="rounded-xl bg-primary px-5 py-2 text-white"
        >
          تلاش مجدد
        </button>
      </div>
    );
  }

  if (status !== "authenticated") return <Loading variant="page" />;

  return <>{children}</>;
}
