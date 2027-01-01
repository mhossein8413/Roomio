import type { ChangeEvent } from "react";
import { SectionTitle } from "@/src/components/ui/sectionTitle";
import Image from "next/image";


export function ProfilePhotoSection({
  preview,
  onChange,
}: {
  preview: string;
  onChange: (e: ChangeEvent<HTMLInputElement>) => void;
}) {
  return (
    <section className="h-full rounded-2xl border border-white/20 bg-white/30 p-5 sm:p-7 backdrop-blur-xl backdrop-saturate-150 shadow-xl shadow-white/20 lg:col-span-1`">
      <SectionTitle
        number="۱"
        title="تصویر پروفایل"
        description="یک تصویر برای پروفایل دانشجویی خود انتخاب کن."
      />

      <div className="flex flex-col items-center gap-4 sm:flex-row lg:flex-col lg:items-center">
<div className="relative flex h-28 w-28 shrink-0 items-center justify-center overflow-hidden rounded-full border-2 border-dashed border-border bg-card-secondary">
  {preview ? (
    <Image
      src={preview}
      alt="تصویر پروفایل"
      fill
      sizes="112px"
      unoptimized
      className="object-cover"
    />
  ) : (
    <svg
      width="38"
      height="38"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      className="text-muted-foreground"
    >
      <circle cx="12" cy="8" r="4" />
      <path d="M5 21v-2a7 7 0 0 1 14 0v2" />
    </svg>
  )}
</div>

        <div className="text-center sm:text-right lg:text-center">
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl bg-primary px-5 py-3 text-sm font-medium text-white transition hover:opacity-90">
            انتخاب تصویر
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              className="hidden"
              onChange={onChange}
            />
          </label>
          <p className="mt-2 text-xs text-muted-foreground">
            JPEG، PNG یا WebP، حداکثر ۵ مگابایت
          </p>
          <p className="mt-1 text-xs text-muted-foreground">
            انتخاب تصویر اختیاری است.
          </p>
        </div>
      </div>
    </section>
  );
}