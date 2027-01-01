
"use client";

import {
  UserRound,
  RefreshCw,
  AlertCircle,
} from "lucide-react";

import { useAdminProfile } from "../hooks/useAdminProfile";

import AdminProfileHeader from "./adminProfileHeader";
import AdminPersonalInfo from "./adminPersonalInfo";
import AdminOrganizationCard from "./adminOrganizationCard";
import AdminSecurityCard from "./adminSecurityCard";

export default function AdminProfilePage() {
  const {
    profile,
    status,
    error,
    refetch,
  } = useAdminProfile();

  if (status === "loading") {
    return (
      <div className="mx-auto max-w-[1400px] space-y-6">
        <div>
          <div className="h-7 w-40 animate-pulse rounded-lg bg-card-secondary" />
          <div className="mt-3 h-4 w-64 animate-pulse rounded-lg bg-card-secondary" />
        </div>

        <div className="h-36 animate-pulse rounded-2xl bg-card-secondary" />

        <div className="grid gap-5 xl:grid-cols-3">
          <div className="h-72 animate-pulse rounded-2xl bg-card-secondary xl:col-span-2" />
          <div className="h-72 animate-pulse rounded-2xl bg-card-secondary" />
        </div>
      </div>
    );
  }

  if (status === "error" || !profile) {
    return (
      <div className="flex min-h-[400px] flex-col items-center justify-center rounded-2xl border border-border bg-card p-6 text-center">
        <div className="flex size-14 items-center justify-center rounded-2xl bg-red-500/10 text-red-500">
          <AlertCircle size={27} />
        </div>

        <h2 className="mt-4 font-bold text-foreground">
          دریافت اطلاعات پروفایل ناموفق بود
        </h2>

        <p className="mt-2 max-w-md text-sm text-muted-foreground">
          {error || "لطفاً دوباره تلاش کنید."}
        </p>

        <button
          type="button"
          onClick={() => void refetch()}
          className="mt-5 flex items-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-sm font-semibold text-white"
        >
          <RefreshCw size={16} />
          تلاش مجدد
        </button>
      </div>
    );
  }

  return (
    <main className="mx-auto w-full max-w-[1400px] space-y-6 pb-8">
      <div className="flex items-center gap-3">
        <div className="flex size-11 items-center justify-center rounded-xl bg-primary/10 text-primary">
          <UserRound size={22} />
        </div>

        <div>
          <h1 className="text-xl font-extrabold text-foreground">
            پروفایل مدیر
          </h1>

          <p className="mt-1 text-xs text-muted-foreground">
            اطلاعات حساب کاربری و سازمان محل فعالیت
          </p>
        </div>
      </div>

      <AdminProfileHeader profile={profile} />

      <div className="grid items-start gap-5 xl:grid-cols-3">
        <div className="space-y-5 xl:col-span-2">
          <AdminPersonalInfo profile={profile} />

          <AdminSecurityCard />
        </div>

        <div>
          <AdminOrganizationCard profile={profile} />
        </div>
      </div>
    </main>
  );
}
