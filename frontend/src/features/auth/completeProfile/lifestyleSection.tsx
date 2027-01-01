import { SectionTitle } from "@/src/components/ui/sectionTitle";
import { ChoiceGroup } from "@/src/components/ui/choiceGroup";
import {
  sleepScheduleOptions,
  cleanlinessOptions,
  noiseToleranceOptions,
  studyHabitOptions,
  socialPersonalityOptions,
  smokingOptions,
} from "../lib/constants";
import type { ProfileForm } from "../types/auth.types";

export function LifestyleSection({
  form,
  updateField,
}: {
  form: ProfileForm;
  updateField: (name: string, value: string) => void;
}) {
  return (
    <section className="h-full rounded-2xl border border-white/20 bg-white/30 p-5 sm:p-7 backdrop-blur-xl backdrop-saturate-150 shadow-xl shadow-white/20">
      <SectionTitle
        number="۳"
        title="سبک زندگی و عادت‌ها"
        description="این اطلاعات به شناخت بهتر سبک زندگی و سازگاری با هم‌اتاقی کمک می‌کنند."
      />

      <div className="grid gap-7 lg:grid-cols-2">
        <ChoiceGroup
          label="برنامه خواب شما چگونه است؟ *"
          name="sleepSchedule"
          value={form.sleepSchedule}
          onChange={(v) => updateField("sleepSchedule", v)}
          options={sleepScheduleOptions}
        />
        <ChoiceGroup
          label="حساسیت شما نسبت به نظافت چقدر است؟ *"
          name="cleanliness"
          value={form.cleanliness}
          onChange={(v) => updateField("cleanliness", v)}
          options={cleanlinessOptions}
        />
        <ChoiceGroup
          label="میزان تحمل سروصدا در محیط چقدر است؟ *"
          name="noiseTolerance"
          value={form.noiseTolerance}
          onChange={(v) => updateField("noiseTolerance", v)}
          options={noiseToleranceOptions}
        />
        <ChoiceGroup
          label="عادت مطالعه شما چیست؟ *"
          name="studyHabit"
          value={form.studyHabit}
          onChange={(v) => updateField("studyHabit", v)}
          options={studyHabitOptions}
        />
        <ChoiceGroup
          label="روحیه اجتماعی خود را چطور توصیف می‌کنید؟ *"
          name="socialPersonality"
          value={form.socialPersonality}
          onChange={(v) => updateField("socialPersonality", v)}
          options={socialPersonalityOptions}
        />
        <ChoiceGroup
          label="وضعیت مصرف دخانیات *"
          name="smoking"
          value={form.smoking}
          onChange={(v) => updateField("smoking", v)}
          options={smokingOptions}
        />
      </div>
    </section>
  );
}