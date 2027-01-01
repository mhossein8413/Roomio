"use client";

import { useEffect, useState, type FormEvent, type ChangeEvent } from "react";
import { authApi } from "../api/authApi";
import { completeStudentProfile } from "../api/profileApi";
import { useAuthStore } from "../contexts/authContext";
import { getHomePath } from "../lib/redirect";

import { ProfilePhotoSection } from "./profilePhotoSection";
import { AcademicSection } from "./academicSection";
import { LifestyleSection } from "./lifestyleSection";
import { SensitivitiesSection } from "./sensetivitiesSection";
import { DescriptionSection } from "./descriptionSection";
import { FormActions } from "./formActions";

import {
  initialProfileForm,
  type ProfileForm,
  type StudentAcademicProfile,
} from "../types/auth.types";

export function CompleteProfileForm() {
  const logout = useAuthStore((state) => state.logout);
  const [academic, setAcademic] = useState<StudentAcademicProfile | null>(null);
  const [loading, setLoading] = useState(false);

  const [photo, setPhoto] = useState<File | null>(null);
  const [photoPreview, setPhotoPreview] = useState("");
  const [error, setError] = useState("");
  const [form, setForm] = useState<ProfileForm>(initialProfileForm);

  useEffect(() => {
    authApi
      .getMe()
      .then((response) => {
        const profile = response.context?.student?.student_profile;
        if (profile) setAcademic(profile);
        else setError("اطلاعات تحصیلی شما یافت نشد.");
      })
      .catch(() =>
        setError("دریافت اطلاعات تحصیلی ناموفق بود. صفحه را دوباره بارگذاری کنید.")
      );
  }, []);

  const updateField = (name: string, value: string) => {
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handlePhotoChange = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
      setError("فقط تصویر JPEG، PNG یا WebP مجاز است.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setError("حجم تصویر نباید بیشتر از ۵ مگابایت باشد.");
      return;
    }

    setError("");
    setPhoto(file);

    const reader = new FileReader();
    reader.onload = () => setPhotoPreview(String(reader.result));
    reader.readAsDataURL(file);
  };

  const toggleSensitivity = (value: string) => {
    setForm((prev) => ({
      ...prev,
      environmentalSensitivities: prev.environmentalSensitivities.includes(value)
        ? prev.environmentalSensitivities.filter((i) => i !== value)
        : value === "هیچ‌کدام"
          ? [value]
          : [
              ...prev.environmentalSensitivities.filter((i) => i !== "هیچ‌کدام"),
              value,
            ],
    }));
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError("");

    const required: (keyof ProfileForm)[] = [
      "sleepSchedule",
      "cleanliness",
      "noiseTolerance",
      "studyHabit",
      "socialPersonality",
      "smoking",
      "description",
      "environmentalSensitivities"
    ];

    if (required.some((k) => !form[k])) {
      setError("لطفاً تمام فیلدهای ضروری را تکمیل کنید.");
      return;
    }
    

    if (loading) return;

    if (!academic?.major || !academic.degree || !academic.entry_year) {
      setError("اطلاعات تحصیلی شما ناقص است. با مدیر مجموعه تماس بگیرید.");
      return;
    }

    setLoading(true);

    try {
      await completeStudentProfile(academic, form, photo);
      const { user } = await authApi.getMe();

      if (user.must_complete_profile) {
        setError("تکمیل پروفایل هنوز تأیید نشده است.");
        return;
      }

      window.location.replace(getHomePath(user));
    } catch (err) {
      setError(err instanceof Error ? err.message : "ثبت پروفایل ناموفق بود.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div className="grid items-start gap-6 lg:grid-cols-3">
        <ProfilePhotoSection preview={photoPreview} onChange={handlePhotoChange} />
        <AcademicSection academic={academic} />
      </div>

      <LifestyleSection form={form} updateField={updateField} />

      <div className="grid items-start gap-6 lg:grid-cols-2">
        <SensitivitiesSection form={form} toggleSensitivity={toggleSensitivity} />
        <DescriptionSection form={form} updateField={updateField} />
      </div>

      {error && (
        <div className="rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      <FormActions
        loading={loading}
        onLogout={async () => {
          await logout();
          window.location.replace("/login");
        }}
      />
    </form>
  );
}