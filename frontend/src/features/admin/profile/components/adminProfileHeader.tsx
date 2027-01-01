
import {
  ShieldCheck,
  UserRound,
  Mail,
} from "lucide-react";

import type { AdminProfileData } from "../types/adminProfile.types";

interface Props {
  profile: AdminProfileData;
}

export default function AdminProfileHeader({ profile }: Props) {
  const { user, organization } = profile;

  const fullName =
    `${user.first_name} ${user.last_name}`.trim();

  return (
    <section className="relative overflow-hidden rounded-2xl border border-border bg-card p-5 sm:p-7">
      <div className="pointer-events-none absolute -left-10 -top-10 size-40 rounded-full bg-primary/10 blur-3xl" />

      <div className="relative flex flex-col gap-5 sm:flex-row sm:items-center">
        <div className="flex size-20 shrink-0 items-center justify-center rounded-2xl bg-primary/10 text-primary">
          <UserRound size={38} />
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-xl font-extrabold text-foreground">
              {fullName || user.username || "مدیر سازمان"}
            </h1>

            <span className="flex items-center gap-1 rounded-full bg-primary/10 px-2.5 py-1 text-[11px] font-medium text-primary">
              <ShieldCheck size={14} />
              مدیر سازمان
            </span>
          </div>

          <div className="mt-3 flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
            <span className="flex items-center gap-1.5">
              <Mail size={14} />
              {user.email}
            </span>

            {user.username && (
              <span>
                نام کاربری: {user.username}
              </span>
            )}
          </div>
        </div>

        <div className="rounded-xl border border-border bg-background px-4 py-3">
          <p className="text-[11px] text-muted-foreground">
            شناسه کاربری
          </p>

          <p className="mt-1 text-sm font-bold text-foreground" dir="ltr">
            #{user.id}
          </p>
        </div>
      </div>

      {organization && (
        <div className="relative mt-5 flex items-center gap-2 border-t border-border pt-4 text-sm text-muted-foreground">
          <ShieldCheck size={17} className="text-primary" />
          حساب کاربری مرتبط با سازمان:

          <span className="font-semibold text-foreground">
            {organization.name}
          </span>
        </div>
      )}
    </section>
  );
}
