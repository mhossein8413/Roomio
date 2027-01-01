
"use client";

import { useState, type FormEvent } from "react";
import { authApi } from "../api/authApi";
import { getHomePath } from "../lib/redirect";
import axios from "axios";
import StarfieldBackground from "@/src/components/layouts/backgrands/StarfieldBackground";
export default function ChangePasswordPage() {
  const [form, setForm] = useState({
    currentPassword: "",
    newPassword: "",
    confirmPassword: "",
  });

  const [showPasswords, setShowPasswords] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const updateField = (field: string, value: string) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  
const handleSubmit = async (
  event: FormEvent<HTMLFormElement>
) => {
  event.preventDefault();
  setError("");

  if (form.newPassword.length < 12) {
    setError("رمز جدید باید حداقل ۱۲ کاراکتر باشد.");
    return;
  }

  if (form.newPassword !== form.confirmPassword) {
    setError("تکرار رمز عبور مطابقت ندارد.");
    return;
  }

  if (form.currentPassword === form.newPassword) {
    setError("رمز جدید باید متفاوت از رمز فعلی باشد.");
    return;
  }

  setLoading(true);

  try {
   const response = await authApi.changePassword({
  current_password: form.currentPassword,
  new_password: form.newPassword,
  confirm_password: form.confirmPassword,
});

if (!response.success) {
  throw new Error(
    response.message || "تغییر رمز عبور ناموفق بود."
  );
}

// وضعیت جدید از me خوانده می‌شود و کوکی‌ها هم همگام می‌شوند.
const { user } = await authApi.getMe();

if (user.must_change_password) {
  setError("تغییر رمز عبور هنوز تکمیل نشده است.");
  return;
}

window.location.replace(getHomePath(user));
  } catch (error) {
    if (axios.isAxiosError(error)) {
      setError(
        error.response?.data?.message ??
        "تغییر رمز عبور ناموفق بود."
      );
    } else {
      setError("خطا در ارتباط با سرور.");
    }
  } finally {
    setLoading(false);
  }
};

  const fields = [
    {
      name: "currentPassword",
      label: "رمز عبور فعلی",
      placeholder: "رمز عبور فعلی خود را وارد کنید",
    },
    {
      name: "newPassword",
      label: "رمز عبور جدید",
      placeholder: "رمز عبور جدید را وارد کنید",
    },
    {
      name: "confirmPassword",
      label: "تکرار رمز عبور جدید",
      placeholder: "رمز عبور جدید را مجدداً وارد کنید",
    },
  ] as const;

  return (
    <main
      dir="rtl"
      className="flex min-h-screen items-center justify-center  bg-[linear-gradient(135deg,rgba(56,132,255,0.35)_0%,rgba(56,132,255,0.12)_25%,transparent_45%),linear-gradient(135deg,rgba(217,243,240,0.64),transparent_38%),linear-gradient(315deg,rgba(205,217,232,0.55),transparent_40%)] bg-background px-4 py-10"
    >
      <div className="hidden dark:block">
        <StarfieldBackground />
      </div>
      <div className="w-full max-w-md">

        {/* Header */}
        <div className="mb-8 text-center">
          <div className="mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/10 text-primary">
            <svg
              viewBox="0 0 24 24"
              width="32"
              height="32"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.7"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <rect x="3" y="11" width="18" height="11" rx="2" />
              <path d="M7 11V7a5 5 0 0 1 10 0v4" />
              <path d="M12 15v3" />
            </svg>
          </div>

          <h1 className="text-2xl font-bold text-foreground">
            تغییر رمز عبور
          </h1>

          <p className="mt-3 text-sm leading-7 text-muted-foreground">
            برای فعال‌سازی حساب کاربری خود، لازم است رمز عبورتان را تغییر دهید.
          </p>
        </div>

        {/* Form */}
        <div className="rounded-2xl border border-border bg-card p-6 shadow-sm sm:p-8">

          <form onSubmit={handleSubmit} className="space-y-5">

            {fields.map((field) => (
              <div key={field.name}>
                <label
                  htmlFor={field.name}
                  className="mb-2 block text-sm font-medium text-foreground"
                >
                  {field.label}
                </label>

                <input
                  id={field.name}
                  type={showPasswords ? "text" : "password"}
                  value={form[field.name]}
                  onChange={(e) =>
                    updateField(field.name, e.target.value)
                  }
                  placeholder={field.placeholder}
                  autoComplete={
                    field.name === "currentPassword"
                      ? "current-password"
                      : "new-password"
                  }
                  required
                  className="w-full rounded-xl border border-border bg-background px-4 py-3 text-sm text-foreground outline-none transition placeholder:text-muted-foreground/60 focus:border-primary focus:ring-2 focus:ring-primary/10"
                />
              </div>
            ))}

            <label className="flex cursor-pointer items-center gap-2 text-sm text-muted-foreground">
              <input
                type="checkbox"
                checked={showPasswords}
                onChange={(e) => setShowPasswords(e.target.checked)}
                className="h-4 w-4 accent-teal-700"
              />
              نمایش رمزهای عبور
            </label>

            {/* Password requirement */}
            <div className="rounded-xl bg-card-secondary p-4">
              <p className="mb-2 text-xs font-semibold text-foreground">
                شرایط رمز عبور جدید
              </p>

              <div className="flex items-center gap-2 text-xs">
                <span
                  className={
                    form.newPassword.length >= 12
                      ? "text-green-600"
                      : "text-muted-foreground"
                  }
                >
                  {form.newPassword.length >= 12 ? "✓" : "○"}
                </span>

                <span className="text-muted-foreground">
                  حداقل ۱۲ کاراکتر
                </span>
              </div>
            </div>

            {error && (
              <p
                role="alert"
                className="rounded-xl border border-red-300 bg-red-50 p-3 text-sm text-red-600"
              >
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-primary px-5 py-3.5 text-sm font-bold text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? "در حال ثبت تغییرات..." : "تغییر رمز عبور"}
            </button>

          </form>
        </div>

        <p className="mt-6 text-center text-xs text-muted-foreground">
          پس از تغییر موفق رمز عبور، به مرحله بعد منتقل می‌شوید.
        </p>

      </div>
    </main>
  );
}
