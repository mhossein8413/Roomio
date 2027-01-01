import { SectionTitle } from "@/src/components/ui/sectionTitle";
import type { StudentAcademicProfile } from "../types/auth.types";

const degreeLabels: Record<string, string> = {
  ASSOCIATE: "کاردانی",
  BACHELOR: "کارشناسی",
  MASTER: "کارشناسی ارشد",
  DOCTORATE: "دکتری",
};

export function AcademicSection({
  academic,
}: {
  academic: StudentAcademicProfile | null;
}) {
  const fields = [
    { label: "رشته تحصیلی", value: academic?.major, wide: true },
    {
      label: "مقطع تحصیلی",
      value: academic?.degree && (degreeLabels[academic.degree] ?? academic.degree),
    },
    { label: "سال ورود", value: academic?.entry_year },
  ];

  return (
    <section className="h-full rounded-2xl border border-white/20 bg-white/30 p-5 sm:p-7 backdrop-blur-xl backdrop-saturate-150 shadow-xl shadow-white/20 lg:col-span-2">
      <SectionTitle
        number="۲"
        title="اطلاعات تحصیلی"
        description="این اطلاعات توسط مجموعه ثبت شده و قابل تغییر نیست."
      />

      <div className="grid gap-5 sm:grid-cols-2">
        {fields.map((field) => (
          <label key={field.label} className={field.wide ? "sm:col-span-2" : ""}>
            <span className="mb-2 block text-sm font-medium text-foreground">
              {field.label}
            </span>
            <input
              className="w-full cursor-not-allowed rounded-xl border border-border bg-card-secondary px-4 py-3 text-sm text-foreground opacity-70 outline-none"
              value={field.value ?? "—"}
              readOnly
              disabled
            />
          </label>
        ))}
      </div>
    </section>
  );
}
