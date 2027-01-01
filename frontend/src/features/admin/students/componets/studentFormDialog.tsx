"use client";

import { useState } from "react";
import type { Student, StudentFormValues } from "../types/student.types";

interface Props {
  student: Student | null;
  onClose: () => void;
  onSubmit: (values: StudentFormValues) => Promise<void> | void;
  saving?: boolean;
}

const inputClass =
  "h-11 w-full rounded-xl border border-border bg-background px-3 text-sm text-foreground outline-none transition focus:border-primary";

export default function StudentFormDialog({ student, onClose, onSubmit, saving = false }: Props) {
  const [form, setForm] = useState<StudentFormValues>({
    studentNumber: student?.studentNumber ?? "",
    nationalId: "",
    firstName: student?.firstName ?? "",
    lastName: student?.lastName ?? "",
    email: student?.email ?? "",
    phone: student?.phone ?? "",
    gender: student?.gender ?? "male",
    major: student?.major ?? "",
    degree: student?.degree ?? "BACHELOR",
    entryYear: student?.entryYear ?? 1405,
    status: student?.status ?? "active",
  });
  const [error, setError] = useState("");

  const change = (field: keyof StudentFormValues, value: string | number) =>
    setForm((prev) => ({ ...prev, [field]: value }));

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError("");
    if (!form.firstName.trim() || !form.lastName.trim() || !form.studentNumber.trim() ||
        !form.email.trim() || !form.phone.trim() || !form.major.trim()) {
      setError("لطفاً تمام فیلدهای ضروری را تکمیل کنید.");
      return;
    }
    if (!/^\d{8,12}$/.test(form.studentNumber)) {
      setError("شماره دانشجویی باید بین ۸ تا ۱۲ رقم باشد.");
      return;
    }
    if (!student && !/^\d{10}$/.test(form.nationalId)) {
      setError("کد ملی باید دقیقاً ۱۰ رقم باشد.");
      return;
    }
    if (!/^09\d{9}$/.test(form.phone)) {
      setError("شماره تماس معتبر نیست.");
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) {
      setError("ایمیل واردشده معتبر نیست.");
      return;
    }
    try {
      await onSubmit(form);
    } catch (err) {
      setError(err instanceof Error ? err.message : "ثبت اطلاعات ناموفق بود.");
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4" onMouseDown={(e) => {
      if (e.target === e.currentTarget && !saving) onClose();
    }}>
      <div dir="rtl" className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-border bg-card p-6">
        <div className="mb-6">
          <h2 className="text-lg font-bold text-foreground">{student ? "ویرایش اطلاعات دانشجو" : "افزودن دانشجوی جدید"}</h2>
          <p className="mt-1 text-sm text-muted-foreground">اطلاعات موردنیاز دانشجو را وارد کنید.</p>
        </div>
        <form onSubmit={handleSubmit} className="space-y-5">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Field label="نام"><input className={inputClass} value={form.firstName} onChange={(e) => change("firstName", e.target.value)} required /></Field>
            <Field label="نام خانوادگی"><input className={inputClass} value={form.lastName} onChange={(e) => change("lastName", e.target.value)} required /></Field>
            <Field label="شماره دانشجویی"><input className={inputClass} value={form.studentNumber} onChange={(e) => change("studentNumber", e.target.value)} dir="ltr" required /></Field>
            {!student && <Field label="کد ملی"><input className={inputClass} value={form.nationalId} onChange={(e) => change("nationalId", e.target.value)} dir="ltr" maxLength={10} required /></Field>}
            <Field label="شماره تماس"><input className={inputClass} value={form.phone} onChange={(e) => change("phone", e.target.value)} dir="ltr" required /></Field>
            <Field label="ایمیل"><input type="email" className={inputClass} value={form.email} onChange={(e) => change("email", e.target.value)} dir="ltr" required /></Field>
            {!student && <Field label="جنسیت"><select className={inputClass} value={form.gender} onChange={(e) => change("gender", e.target.value)}><option value="male">مرد</option><option value="female">زن</option></select></Field>}
            <Field label="رشته تحصیلی"><input className={inputClass} value={form.major} onChange={(e) => change("major", e.target.value)} required /></Field>
            <Field label="مقطع تحصیلی"><select className={inputClass} value={form.degree} onChange={(e) => change("degree", e.target.value)}><option value="ASSOCIATE">کاردانی</option><option value="BACHELOR">کارشناسی</option><option value="MASTER">کارشناسی ارشد</option><option value="DOCTORATE">دکتری</option></select></Field>
            <Field label="سال ورود"><input type="number" className={inputClass} value={form.entryYear} onChange={(e) => change("entryYear", Number(e.target.value))} required /></Field>
            <Field label="وضعیت حساب"><select className={inputClass} value={form.status} onChange={(e) => change("status", e.target.value)}><option value="active">فعال</option><option value="inactive">غیرفعال</option><option value="suspended">تعلیق شده</option></select></Field>
          </div>
          {error && <p className="text-sm text-red-500">{error}</p>}
          <div className="flex flex-col-reverse gap-3 pt-2 sm:flex-row sm:justify-end">
            <button type="button" disabled={saving} onClick={onClose} className="h-11 rounded-xl border border-border px-5 text-sm text-foreground">انصراف</button>
            <button type="submit" disabled={saving} className="h-11 rounded-xl bg-primary px-5 text-sm font-medium text-white disabled:opacity-50">{saving ? "در حال ذخیره..." : student ? "ذخیره تغییرات" : "ثبت دانشجو"}</button>
          </div>
        </form>
      </div>
    </div>
  );
}

const Field = ({ label, children }: { label: string; children: React.ReactNode }) => (
  <label className="block space-y-2"><span className="text-sm font-medium text-foreground">{label}</span>{children}</label>
);
