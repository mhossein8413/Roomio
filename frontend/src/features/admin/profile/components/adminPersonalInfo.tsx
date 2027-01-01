
import {
  UserRound,
  Mail,
  AtSign,
  Hash,
  ShieldCheck,
} from "lucide-react";

import type { AdminProfileData } from "../types/adminProfile.types";

interface Props {
  profile: AdminProfileData;
}

export default function AdminPersonalInfo({ profile }: Props) {
  const { user } = profile;

  const items = [
    {
      label: "نام",
      value: user.first_name || "ثبت نشده",
      icon: UserRound,
    },
    {
      label: "نام خانوادگی",
      value: user.last_name || "ثبت نشده",
      icon: UserRound,
    },
    {
      label: "آدرس ایمیل",
      value: user.email || "ثبت نشده",
      icon: Mail,
      ltr: true,
    },
    {
      label: "نام کاربری",
      value: user.username || "ثبت نشده",
      icon: AtSign,
    },
    {
      label: "شناسه کاربری",
      value: String(user.id),
      icon: Hash,
    },
    {
      label: "نوع حساب",
      value: "مدیر سازمان",
      icon: ShieldCheck,
    },
  ];

  return (
    <section className="rounded-2xl border border-border bg-card">
      <div className="border-b border-border p-5">
        <h2 className="font-bold text-foreground">
          اطلاعات حساب کاربری
        </h2>

        <p className="mt-1 text-xs text-muted-foreground">
          اطلاعات ثبت‌شده برای حساب مدیر سازمان
        </p>
      </div>

      <div className="grid gap-5 p-5 sm:grid-cols-2">
        {items.map((item) => {
          const Icon = item.icon;

          return (
            <div
              key={item.label}
              className="flex min-w-0 items-start gap-3"
            >
              <div className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-card-secondary text-muted-foreground">
                <Icon size={18} />
              </div>

              <div className="min-w-0 flex-1">
                <p className="text-xs text-muted-foreground">
                  {item.label}
                </p>

                <p
                  dir={item.ltr ? "ltr" : undefined}
                  className={`mt-1 break-words text-sm font-semibold text-foreground ${
                    item.ltr ? "text-right" : ""
                  }`}
                >
                  {item.value}
                </p>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
