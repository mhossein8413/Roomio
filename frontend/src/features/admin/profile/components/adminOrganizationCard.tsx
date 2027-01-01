
import {
  Building2,
  MapPin,
  Hash,
  Phone,
  Mail,
  FileText,
  CircleCheck,
  CircleX,
} from "lucide-react";

import type { AdminProfileData } from "../types/adminProfile.types";

interface Props {
  profile: AdminProfileData;
}

export default function AdminOrganizationCard({ profile }: Props) {
  const organization = profile.organization;

  if (!organization) {
    return (
      <section className="rounded-2xl border border-border bg-card p-5">
        <div className="flex items-center gap-3">
          <div className="flex size-11 items-center justify-center rounded-xl bg-primary/10 text-primary">
            <Building2 size={21} />
          </div>

          <h2 className="font-bold text-foreground">
            سازمان محل فعالیت
          </h2>
        </div>

        <p className="mt-5 rounded-xl bg-card-secondary p-4 text-sm text-muted-foreground">
          اطلاعات سازمانی برای این حساب در پاسخ سرور موجود نیست.
        </p>
      </section>
    );
  }

  const items = [
    {
      label: "کد سازمان",
      value: String(organization.id),
      icon: Hash,
    },
    {
      label: "نوع سازمان",
      value: organization.type || "ثبت نشده",
      icon: Building2,
    },
    {
      label: "شماره تماس سازمان",
      value: organization.contact_phone || "ثبت نشده",
      icon: Phone,
    },
    {
      label: "ایمیل سازمان",
      value: organization.contact_email || "ثبت نشده",
      icon: Mail,
    },
  ];

  return (
    <section className="rounded-2xl border border-border bg-card p-5">
      <div className="flex items-center gap-3">
        <div className="flex size-11 items-center justify-center rounded-xl bg-primary/10 text-primary">
          <Building2 size={21} />
        </div>

        <div className="min-w-0">
          <h2 className="font-bold text-foreground">
            سازمان محل فعالیت
          </h2>

          <p className="mt-1 text-xs text-muted-foreground">
            اطلاعات سازمان مرتبط با حساب مدیر
          </p>
        </div>
      </div>

      <div className="mt-5">
        <p className="text-xs text-muted-foreground">
          نام سازمان
        </p>

        <p className="mt-1 text-base font-bold text-foreground">
          {organization.name}
        </p>
      </div>

      <div className="mt-5 space-y-4">
        {items.map((item) => {
          const Icon = item.icon;

          return (
            <div key={item.label} className="flex items-start gap-2.5">
              <Icon size={17} className="mt-0.5 shrink-0 text-muted-foreground" />

              <div className="min-w-0">
                <p className="text-[11px] text-muted-foreground">
                  {item.label}
                </p>

                <p className="mt-1 break-words text-sm font-medium text-foreground">
                  {item.value}
                </p>
              </div>
            </div>
          );
        })}
      </div>

      {organization.address && (
        <div className="mt-5 flex items-start gap-2.5 border-t border-border pt-4">
          <MapPin size={17} className="mt-0.5 shrink-0 text-muted-foreground" />

          <div>
            <p className="text-[11px] text-muted-foreground">
              آدرس سازمان
            </p>

            <p className="mt-1 text-sm text-foreground">
              {organization.address}
            </p>
          </div>
        </div>
      )}

      {organization.description && (
        <div className="mt-4 flex items-start gap-2.5">
          <FileText size={17} className="mt-0.5 shrink-0 text-muted-foreground" />

          <div>
            <p className="text-[11px] text-muted-foreground">
              توضیحات
            </p>

            <p className="mt-1 text-sm leading-7 text-foreground">
              {organization.description}
            </p>
          </div>
        </div>
      )}

      <div className={`mt-5 flex items-center gap-2 rounded-xl p-3 text-xs font-medium ${
        organization.is_active
          ? "bg-emerald-500/10 text-emerald-600"
          : "bg-red-500/10 text-red-600"
      }`}>
        {organization.is_active ? (
          <CircleCheck size={17} />
        ) : (
          <CircleX size={17} />
        )}

        {organization.is_active
          ? "سازمان فعال است"
          : "سازمان غیرفعال است"}
      </div>
    </section>
  );
}
