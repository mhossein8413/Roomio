import { SectionTitle } from "@/src/components/ui/sectionTitle";
import { sensitivityOptions } from "../lib/constants";
import type { ProfileForm } from "../types/auth.types";

export function SensitivitiesSection({
  form,
  toggleSensitivity,
}: {
  form: ProfileForm;
  toggleSensitivity: (value: string) => void;
}) {
  return (
    <section className="h-full rounded-2xl border border-white/20 bg-white/30 p-5 sm:p-7 backdrop-blur-xl backdrop-saturate-150 shadow-xl shadow-white/20">
      <SectionTitle
        number="۴"
        title="حساسیت‌های محیطی"
        description="مواردی را که در محیط زندگی ممکن است برای شما آزاردهنده باشند انتخاب کنید."
      />

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        {sensitivityOptions.map((item) => {
          const checked = form.environmentalSensitivities.includes(item);

          return (
            <label
              key={item}
              className={`flex cursor-pointer items-center gap-3 rounded-xl border p-3 text-sm transition ${
                checked
                  ? "border-primary bg-primary/10 text-primary"
                  : "border-border text-foreground hover:border-primary/50"
              }`}
            >
              <input
                type="checkbox"
                checked={checked}
                onChange={() => toggleSensitivity(item)}
                className="h-4 w-4 accent-teal-700"
              />
              {item}
            </label>
          );
        })}
      </div>
    </section>
  );
}