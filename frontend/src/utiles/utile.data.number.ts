// src/utils/date.utils.ts

export function toPersianDate(
  input: string | Date | null | undefined,
  format: "short" | "long" | "full" = "short",
): string {
  if (!input) return "";

  const date = typeof input === "string" ? new Date(input) : input;
  if (Number.isNaN(date.getTime())) return "";

  const options: Intl.DateTimeFormatOptions = {
    timeZone: "Asia/Tehran",
    ...(format === "short" && {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }),
    ...(format === "long" && {
      year: "numeric",
      month: "long",
      day: "numeric",
    }),
    ...(format === "full" && {
      weekday: "long",
      year: "numeric",
      month: "long",
      day: "numeric",
    }),
  };

  return new Intl.DateTimeFormat("fa-IR-u-ca-persian", options).format(date);
}


export function toPersianNumber(value: number | string): string {
  return String(value).replace(
    /\d/g,
    (digit) => "۰۱۲۳۴۵۶۷۸۹"[Number(digit)]
  );
}

export function normalizeDigits(value: string): string {
  return value
    .replace(/[۰-۹]/g, (digit) =>
      String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit))
    )
    .replace(/[٠-٩]/g, (digit) =>
      String("٠١٢٣٤٥٦٧٨٩".indexOf(digit))
    );
}