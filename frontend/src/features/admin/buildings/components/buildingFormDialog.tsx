"use client";

import { useState, type FormEvent } from "react";

import type {
  Building,
  BuildingFormValues,
} from "../types/building.types";

interface BuildingFormDialogProps {
  saving?: boolean;
  building?: Building | null;
  onClose: () => void;
  onSubmit: (values: BuildingFormValues) => void;
}

export default function BuildingFormDialog({
  building,
  onClose,
  onSubmit,
  saving = false,
}: BuildingFormDialogProps) {
  const [name, setName] = useState(building?.name ?? "");
  const [code, setCode] = useState(building?.code ?? "");
  const [floors, setFloors] = useState(
    String(building?.floors ?? ""),
  );
  const [gender, setGender] = useState<string>(
    building?.gender ?? "male",
  );
  const [description, setDescription] = useState(building?.description ?? "");
  const [error, setError] = useState("");

  const inputClass =
    "w-full rounded-xl border border-border bg-background px-4 py-3 text-sm text-foreground outline-none transition focus:border-primary";

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving) return;

    const trimmedName = name.trim();
    const trimmedCode = code.trim();
    const trimmedGender = gender.trim();
    const floorCount = Number(floors);

    if (!trimmedName || !trimmedCode || !floors) {
      setError("لطفاً تمام فیلدها را تکمیل کنید.");
      return;
    }

    if (
      !Number.isInteger(floorCount) ||
      floorCount < 1 ||
      floorCount > 30
    ) {
      setError("تعداد طبقات باید عددی بین ۱ تا ۳۰ باشد.");
      return;
    }

    if (!building && trimmedGender !== "male" && trimmedGender !== "female") {
      setError("جنسیت خوابگاه نامعتبر است.");
      return;
    }

    setError("");

    onSubmit({
      name: trimmedName,
      code: trimmedCode,
      floors: floorCount,
      ...(building ? {} : { gender: trimmedGender as "male" | "female" }),
      description: description.trim(),
    });
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        dir="rtl"
        className="w-full max-w-lg rounded-2xl border border-border bg-card p-6 shadow-xl"
      >
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h2 className="text-lg font-bold text-foreground">
              {building ? "ویرایش ساختمان" : "افزودن ساختمان جدید"}
            </h2>

            <p className="mt-1 text-sm text-muted-foreground">
              اطلاعات ساختمان را وارد کنید.
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="بستن"
            className="flex size-9 items-center justify-center rounded-lg text-muted-foreground transition hover:bg-card-secondary hover:text-foreground"
          >
            ✕
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label className="mb-2 block text-sm font-medium text-foreground">
              نام ساختمان
            </label>

            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="مثلاً خوابگاه شهید بهشتی"
              className={inputClass}
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-foreground">
              کد ساختمان
            </label>

            <input
              value={code}
              onChange={(event) => setCode(event.target.value)}
              placeholder="مثلاً A"
              className={inputClass}
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-foreground">
              تعداد طبقات
            </label>

            <input
              type="number"
              min="1"
              max="30"
              value={floors}
              onChange={(event) => setFloors(event.target.value)}
              placeholder="مثلاً ۴"
              className={inputClass}
            />
          </div>

          {!building && <div>
            <label className="mb-2 block text-sm font-medium text-foreground">
              جنسیت بلوک
            </label>

            <select
              className={inputClass}
              value={gender}
              onChange={(event) => setGender(event.target.value)}
            >
              <option value="male">مرد</option>
              <option value="female">زن</option>
            </select>
          </div>}

          <div>
            <label className="mb-2 block text-sm font-medium text-foreground">توضیحات</label>
            <textarea value={description} onChange={(event) => setDescription(event.target.value)} className={inputClass} rows={3} />
          </div>

          {error && (
            <p className="rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-500">
              {error}
            </p>
          )}

          <div className="flex gap-3 pt-2">
            <button
              type="submit"
              disabled={saving}
              className="flex-1 rounded-xl bg-primary px-4 py-3 text-sm font-semibold text-white transition hover:opacity-90"
            >
              {building ? "ذخیره تغییرات" : "افزودن ساختمان"}
            </button>

            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-border px-5 py-3 text-sm font-medium text-foreground transition hover:bg-card-secondary"
            >
              انصراف
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}