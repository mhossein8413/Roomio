"use client";

import { useState, type FormEvent } from "react";

import type {
  Room,
  RoomFormValues,
  RoomStatus,
} from "../types/building.types";

interface RoomFormDialogProps {
  saving?: boolean;
  room?: Room | null;
  buildingName: string;
  floorCount: number;
  onClose: () => void;
  onSubmit: (values: RoomFormValues) => void;
}

export default function RoomFormDialog({
  room,
  buildingName,
  floorCount,
  onClose,
  onSubmit,
  saving = false,
}: RoomFormDialogProps) {
  const [number, setNumber] = useState(room?.number ?? "");
  const [floor, setFloor] = useState(String(room?.floor ?? ""));
  const [capacity, setCapacity] = useState(
    String(room?.capacity ?? ""),
  );
  const [facilities, setFacilities] = useState(
    room?.facilities?.join("، ") ?? "",
  );
  const [status, setStatus] = useState<RoomStatus>(
    room?.status ?? "available",
  );
  const [description, setDescription] = useState(
    room?.description ?? "",
  );
  const [area, setArea] = useState(
    room?.area === null || room?.area === undefined
      ? ""
      : String(room.area),
  );
  const [balcony, setBalcony] = useState(room?.balcony ?? false);
  const [privateBath, setPrivateBath] = useState(
    room?.privateBath ?? false,
  );

  const [error, setError] = useState("");

  const inputClass =
    "w-full rounded-xl border border-border bg-background px-4 py-3 text-sm text-foreground outline-none transition focus:border-primary";

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving) return;

    const roomNumber = number.trim();
    const floorNumber = Number(floor);
    const roomCapacity = Number(capacity);

    if (!roomNumber || !floor || !capacity) {
      setError("لطفاً فیلدهای ضروری را تکمیل کنید.");
      return;
    }

    if (
      !Number.isInteger(floorNumber) ||
      floorNumber < 1 ||
      floorNumber > floorCount
    ) {
      setError(`شماره طبقه باید بین ۱ تا ${floorCount} باشد.`);
      return;
    }

    if (
      !Number.isInteger(roomCapacity) ||
      roomCapacity < 1 ||
      roomCapacity > 100
    ) {
      setError("ظرفیت اتاق باید عددی بین ۱ تا ۱۰۰ باشد.");
      return;
    }

    const parsedFacilities = facilities
      .split(/[،,]/)
      .map((item) => item.trim())
      .filter(Boolean);

    const normalizedArea = area.trim();
    const parsedArea: number | string | null =
      normalizedArea === ""
        ? null
        : Number.isFinite(Number(normalizedArea))
          ? Number(normalizedArea)
          : normalizedArea;

    setError("");

    onSubmit({
      number: roomNumber,
      floor: floorNumber,
      capacity: roomCapacity,
      facilities: parsedFacilities,
      status,
      description: description.trim(),
      area: parsedArea,
      balcony,
      privateBath,
    });
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/50 p-4"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        dir="rtl"
        className="my-auto w-full max-w-lg rounded-2xl border border-border bg-card p-6 shadow-xl"
      >
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h2 className="text-lg font-bold text-foreground">
              {room ? "ویرایش اتاق" : "افزودن اتاق جدید"}
            </h2>

            <p className="mt-1 text-sm text-muted-foreground">
              ساختمان: {buildingName}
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

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-2 block text-sm font-medium text-foreground">
                شماره اتاق
              </label>

              <input
                value={number}
                onChange={(event) => setNumber(event.target.value)}
                placeholder="مثلاً ۲۰۴"
                className={inputClass}
              />
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium text-foreground">
                طبقه
              </label>

              <input
                type="number"
                min={1}
                max={floorCount}
                value={floor}
                onChange={(event) => setFloor(event.target.value)}
                placeholder={`۱ تا ${floorCount}`}
                className={inputClass}
              />
            </div>
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-foreground">
              ظرفیت اتاق (تعداد نفرات)
            </label>

            <input
              type="number"
              min={1}
              value={capacity}
              onChange={(event) => setCapacity(event.target.value)}
              placeholder="مثلاً ۴"
              className={inputClass}
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-foreground">
              متراژ اتاق
            </label>

            <input
              type="text"
              inputMode="decimal"
              value={area}
              onChange={(event) => setArea(event.target.value)}
              placeholder="مثلاً ۲۴ یا 24.5"
              className={inputClass}
            />
            <p className="mt-1 text-xs text-muted-foreground">
              در صورت نداشتن متراژ، این فیلد را خالی بگذارید.
            </p>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <label className="flex cursor-pointer items-center gap-3 rounded-xl border border-border px-4 py-3 text-sm text-foreground">
              <input
                type="checkbox"
                checked={balcony}
                onChange={(event) => setBalcony(event.target.checked)}
                className="size-4 accent-primary"
              />
              دارای بالکن
            </label>

            <label className="flex cursor-pointer items-center gap-3 rounded-xl border border-border px-4 py-3 text-sm text-foreground">
              <input
                type="checkbox"
                checked={privateBath}
                onChange={(event) => setPrivateBath(event.target.checked)}
                className="size-4 accent-primary"
              />
              دارای سرویس بهداشتی اختصاصی
            </label>
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-foreground">
              امکانات اتاق
            </label>

            <input
              value={facilities}
              onChange={(event) => setFacilities(event.target.value)}
              placeholder="مثلاً کولر، یخچال، کمد"
              className={inputClass}
            />

            <p className="mt-1 text-xs text-muted-foreground">
              امکانات را با ویرگول از هم جدا کنید.
            </p>
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-foreground">
              وضعیت اتاق
            </label>

            <select
              value={status}
              onChange={(event) =>
                setStatus(event.target.value as RoomStatus)
              }
              className={inputClass}
            >
              <option value="available">دارای ظرفیت</option>
              <option value="full">تکمیل ظرفیت</option>
              <option value="maintenance">در حال تعمیر</option>
            </select>
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-foreground">
              توضیحات
            </label>

            <textarea
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              placeholder="توضیحات تکمیلی درباره اتاق..."
              rows={3}
              className={`${inputClass} resize-none`}
            />
          </div>

          {error && (
            <p
              role="alert"
              className="rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-500"
            >
              {error}
            </p>
          )}

          <div className="flex gap-3 pt-2">
            <button
              type="submit"
              disabled={saving}
              className="flex-1 rounded-xl bg-primary px-4 py-3 text-sm font-semibold text-white transition hover:opacity-90"
            >
              {room ? "ذخیره تغییرات" : "افزودن اتاق"}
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
