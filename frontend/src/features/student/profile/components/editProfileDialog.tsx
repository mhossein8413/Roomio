"use client";

import { useState, type FormEvent } from "react";
import { Check, X } from "lucide-react";
import EditProfileFormBody from "./editProfileDialogForm";
import type { ProfilePageData, ProfileUpdatePayload } from "../types/profile.types";

interface Props {
  initialData: ProfilePageData;
  onClose: () => void;
  onSave: (updates: ProfileUpdatePayload) => Promise<void>;
  saving?: boolean;
}

const cleanlinessValues: Record<string, number> = { "کم": 2, "متوسط": 3, "زیاد": 4, "خیلی زیاد": 5 };
const noiseValues: Record<string, number> = { "بسیار کم": 1, "کم": 2, "متوسط": 3, "زیاد": 4 };
const socialValues: Record<string, number> = { "درون‌گرا": 1, "متعادل": 3, "برون‌گرا": 5 };
const sleepValues: Record<string, string> = { "سحرخیز": "EARLY_SLEEPER", "شب‌زنده‌دار": "NIGHT_OWL", "معمولی": "NORMAL", "متغیر": "VARIABLE" };
const smokingValues: Record<string, string> = { "مصرف نمی‌کنم": "NONE", "مصرف می‌کنم": "YES", "ترجیح می‌دهم پاسخ ندهم": "PREFER_NOT_TO_SAY" };

export default function EditProfileDialog({ initialData, onClose, onSave, saving = false }: Props) {
  const [lifestyle, setLifestyle] = useState(initialData.lifestyle);
  const [description, setDescription] = useState(initialData.profile.description);
  const [error, setError] = useState("");

  const changePreference = (key: string, value: string) => {
    setLifestyle(current => ({
      ...current,
      preferences: current.preferences.map(item => item.key === key ? { ...item, selected: value } : item),
    }));
  };

  const toggleSensitivity = (value: string) => {
    setLifestyle(current => ({
      ...current,
      sensitivities: current.sensitivities.includes(value)
        ? current.sensitivities.filter(item => item !== value)
        : [...current.sensitivities, value],
    }));
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const selected = Object.fromEntries(lifestyle.preferences.map(p => [p.key, p.selected]));
    if (Object.values(selected).some(value => !value) || !lifestyle.smoking || !description.trim() || lifestyle.sensitivities.length === 0) {
      setError("لطفاً تمام فیلدهای بخش تکمیل پروفایل را تکمیل کنید.");
      return;
    }
    const payload: ProfileUpdatePayload = {
      description: description.trim(),
      lifestyle: {
        sleepSchedule: sleepValues[selected.sleep] ?? selected.sleep,
        cleanlinessSensitivity: cleanlinessValues[selected.cleanliness],
        noiseTolerance: noiseValues[selected.noise],
        studyHabits: selected.study,
        socialLevel: socialValues[selected.social],
        smokingHabit: smokingValues[lifestyle.smoking] ?? lifestyle.smoking,
        sensitivities: lifestyle.sensitivities,
      },
    };
    if (Object.values(payload.lifestyle).some(v => v === undefined)) {
      setError("یکی از مقادیر انتخاب‌شده معتبر نیست.");
      return;
    }
    setError("");
    try {
      await onSave(payload);
    } catch (e) {
      setError(e instanceof Error ? e.message : "ذخیره تغییرات ناموفق بود.");
    }
  };

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/55 p-3 backdrop-blur-sm sm:p-6" role="dialog" aria-modal="true" aria-labelledby="edit-profile-title" onMouseDown={e => { if (e.target === e.currentTarget && !saving) onClose(); }}>
      <form onSubmit={handleSubmit} className="flex max-h-[95vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-border bg-card shadow-2xl">
        <div className="flex items-center justify-between border-b border-border p-5">
          <div>
            <h2 id="edit-profile-title" className="text-base font-bold">ویرایش پروفایل</h2>
            <p className="mt-1 text-xs text-muted-foreground">اطلاعات قابل ویرایش پروفایل خود را به‌روزرسانی کنید.</p>
          </div>
          <button type="button" disabled={saving} onClick={onClose} aria-label="بستن پنجره" className="flex h-9 w-9 items-center justify-center rounded-lg text-muted-foreground hover:bg-card-secondary"><X size={19} /></button>
        </div>
        <EditProfileFormBody profile={initialData.profile} lifestyle={lifestyle} description={description} onDescriptionChange={setDescription} onPreferenceChange={changePreference} onSmokingChange={value => setLifestyle(current => ({ ...current, smoking: value }))} onSensitivityToggle={toggleSensitivity} error={error} />
        <div className="flex flex-col-reverse gap-2 border-t border-border p-4 sm:flex-row sm:justify-start sm:p-5">
          <button type="button" disabled={saving} onClick={onClose} className="h-10 rounded-xl border border-border px-5 text-xs font-semibold">انصراف</button>
          <button type="submit" disabled={saving} className="inline-flex h-10 items-center justify-center gap-2 rounded-xl bg-primary px-5 text-xs font-semibold text-white disabled:opacity-60">
            <Check size={16} />{saving ? "در حال ذخیره..." : "ذخیره تغییرات"}
          </button>
        </div>
      </form>
    </div>
  );
}
