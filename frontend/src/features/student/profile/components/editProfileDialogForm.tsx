import type { ProfileData, LifestyleData } from "../types/profile.types";
import { PROFILE_OPTIONS } from "../api/constants";

interface Props {
  profile: ProfileData;
  lifestyle: LifestyleData;
  description: string;
  onDescriptionChange: (value: string) => void;
  onPreferenceChange: (key: string, value: string) => void;
  onSmokingChange: (value: string) => void;
  onSensitivityToggle: (value: string) => void;
  error: string;
}

const inputClass = "h-11 w-full rounded-xl border border-border bg-background px-3 text-sm text-foreground outline-none focus:border-primary";

export default function EditProfileFormBody({
  profile, lifestyle, description, onDescriptionChange,
  onPreferenceChange, onSmokingChange, onSensitivityToggle, error,
}: Props) {
  return (
    <div className="overflow-y-auto p-5">
      <section>
        <h3 className="mb-4 text-sm font-bold text-foreground">اطلاعات ثبت‌شده</h3>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {[
            ["نام و نام خانوادگی", profile.name], ["شماره دانشجویی", profile.studentId],
            ["ایمیل", profile.email], ["شماره تماس", profile.phone],
            ["رشته تحصیلی", profile.major], ["مقطع تحصیلی", profile.degree],
            ["جنسیت", profile.gender], ["سال ورود", profile.entryYear],
          ].map(([label, value]) => (
            <div key={label} className="rounded-xl border border-border p-3">
              <p className="mb-1 text-[11px] text-muted-foreground">{label}</p>
              <p className="text-sm font-medium text-foreground">{value || "ثبت نشده"}</p>
            </div>
          ))}
        </div>
        <p className="mt-2 text-[11px] text-muted-foreground">اطلاعات هویتی و تحصیلی از اطلاعات ثبت‌نام دریافت می‌شوند و در این بخش قابل ویرایش نیستند.</p>
      </section>

      <section className="mt-7 border-t border-border pt-6">
        <h3 className="mb-4 text-sm font-bold text-foreground">سبک زندگی و عادت‌ها</h3>
        <div className="grid gap-4 sm:grid-cols-2">
          {lifestyle.preferences.map((pref) => (
            <fieldset key={pref.key} className="rounded-xl border border-border p-3">
              <legend className="px-1 text-xs font-semibold">{pref.title}</legend>
              <div className="mt-2 flex flex-wrap gap-2">
                {pref.options.map(option => (
                  <label key={option} className={`cursor-pointer rounded-lg border px-3 py-2 text-[11px] ${pref.selected === option ? "border-primary/30 bg-primary/10 font-semibold text-primary" : "border-border text-muted-foreground"}`}>
                    <input className="sr-only" type="radio" name={pref.key} checked={pref.selected === option} onChange={() => onPreferenceChange(pref.key, option)} />
                    {option}
                  </label>
                ))}
              </div>
            </fieldset>
          ))}
          <label className="block">
            <span className="mb-2 block text-xs font-semibold">وضعیت مصرف دخانیات</span>
            <select className={inputClass} value={lifestyle.smoking} onChange={e => onSmokingChange(e.target.value)}>
              <option value="">انتخاب کنید</option>
              {PROFILE_OPTIONS.smoking.map(v => <option key={v} value={v}>{v}</option>)}
            </select>
          </label>
        </div>
      </section>

      <section className="mt-7 border-t border-border pt-6">
        <h3 className="mb-3 text-sm font-bold text-foreground">حساسیت‌های محیطی</h3>
        <div className="flex flex-wrap gap-2">
          {PROFILE_OPTIONS.sensitivities.map(item => {
            const checked = lifestyle.sensitivities.includes(item);
            return <label key={item} className={`cursor-pointer rounded-lg border px-3 py-2 text-xs ${checked ? "border-primary/30 bg-primary/10 font-semibold text-primary" : "border-border text-muted-foreground"}`}>
              <input className="sr-only" type="checkbox" checked={checked} onChange={() => onSensitivityToggle(item)} />
              {item}
            </label>;
          })}
          <label className={`cursor-pointer rounded-lg border px-3 py-2 text-xs ${lifestyle.sensitivities.length === 0 ? "border-primary/30 bg-primary/10 text-primary" : "border-border text-muted-foreground"}`}>
            <input className="sr-only" type="checkbox" checked={lifestyle.sensitivities.length === 0} onChange={() => lifestyle.sensitivities.forEach(onSensitivityToggle)} />
            هیچ‌کدام
          </label>
        </div>
      </section>

      <section className="mt-7 border-t border-border pt-6">
        <h3 className="mb-3 text-sm font-bold text-foreground">توضیحات تکمیلی</h3>
        <textarea className={`${inputClass} min-h-32 resize-y py-3`} value={description} onChange={e => onDescriptionChange(e.target.value)} maxLength={1000} placeholder="هر نکته‌ای که هم‌اتاقی آینده‌تان بهتر است بداند..." />
        <p className="mt-1 text-left text-xs text-muted-foreground">{description.length}/1000</p>
      </section>
      {error && <p role="alert" className="mt-5 rounded-xl bg-red-500/10 p-3 text-xs text-red-600">{error}</p>}
    </div>
  );
}
