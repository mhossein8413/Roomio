import { SectionTitle } from "@/src/components/ui/sectionTitle";
import type { ProfileForm } from "../types/auth.types";

export function DescriptionSection({
  form,
  updateField,
}: {
  form: ProfileForm;
  updateField: (name: string, value: string) => void;
}) {
  return (
    <section className="h-full rounded-2xl border border-white/20 bg-white/30 p-5 sm:p-7 backdrop-blur-xl backdrop-saturate-150 shadow-xl shadow-white/20">
      <SectionTitle
        number="۵"
        title="توضیحات تکمیلی"
        description="هر نکته دیگری که فکر می‌کنی هم‌اتاقی آینده‌ات بهتر است بداند، بنویس."
      />

      <textarea
        className=" w-full rounded-xl border border-border bg-card px-4 py-3 text-sm text-foreground outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/10 min-h-32 resize-y lg:min-h-[15rem]"
        placeholder="مثلاً درباره عادت‌ها، علایق، برنامه روزانه یا انتظارات خود از هم‌اتاقی..."
        value={form.description}
        onChange={(e) => updateField("description", e.target.value)}
        maxLength={1000}
      />

      <p className="mt-2 text-left text-xs text-muted-foreground">
        {form.description.length}/1000
      </p>
    </section>
  );
}