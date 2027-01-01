
import Link from "next/link";

import {
  ShieldCheck,
  KeyRound,
  ChevronLeft,
  LockKeyhole,
} from "lucide-react";

export default function AdminSecurityCard() {
  return (
    <section className="rounded-2xl border border-border bg-card p-5">
      <div className="flex items-center gap-3">
        <div className="flex size-11 items-center justify-center rounded-xl bg-emerald-500/10 text-emerald-600">
          <ShieldCheck size={21} />
        </div>

        <div>
          <h2 className="font-bold text-foreground">
            امنیت حساب
          </h2>

          <p className="mt-1 text-xs text-muted-foreground">
            مدیریت امنیت و رمز عبور
          </p>
        </div>
      </div>

      <div className="mt-5 rounded-xl border border-border p-4">
        <div className="flex items-center gap-3">
          <LockKeyhole size={19} className="text-primary" />

          <div className="min-w-0 flex-1">
            <p className="text-sm font-semibold text-foreground">
              رمز عبور حساب
            </p>

            <p className="mt-1 text-xs leading-6 text-muted-foreground">
              برای حفظ امنیت حساب خود، رمز عبور را به‌صورت دوره‌ای تغییر دهید.
            </p>
          </div>
        </div>

        <Link
          href="/change-password"
          className="mt-4 flex w-full items-center justify-between rounded-xl bg-primary/10 px-3 py-3 text-xs font-semibold text-primary transition-colors hover:bg-primary/20"
        >
          <span className="flex items-center gap-2">
            <KeyRound size={16} />
            تغییر رمز عبور
          </span>

          <ChevronLeft size={17} />
        </Link>
      </div>
    </section>
  );
}
