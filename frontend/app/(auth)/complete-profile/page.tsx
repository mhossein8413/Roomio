import { CompleteProfileForm } from "@/src/features/auth/completeProfile/completeProfileForm";
import StarfieldBackground from "@/src/components/layouts/backgrands/StarfieldBackground";
export default function CompleteProfilePage() {
  return (
    <main
      dir="rtl"
      className="min-h-screen bg-[linear-gradient(135deg,rgba(56,132,255,0.35)_0%,rgba(56,132,255,0.12)_25%,transparent_45%),linear-gradient(135deg,rgba(217,243,240,0.64),transparent_38%),linear-gradient(315deg,rgba(205,217,232,0.55),transparent_40%)] bg-background px-4 py-8 sm:px-6 sm:py-12"
    >
      <div className="hidden dark:block">
        <StarfieldBackground />
      </div>
      <div className="mx-auto max-w-6xl">
        {/* Header */}
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-primary/10 text-primary">
            <svg
              width="28"
              height="28"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.7"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <circle cx="12" cy="8" r="4" />
              <path d="M5 21v-2a7 7 0 0 1 14 0v2" />
            </svg>
          </div>

          <h1 className="text-2xl font-bold text-foreground sm:text-3xl">
            تکمیل پروفایل دانشجویی
          </h1>

          <p className="mx-auto mt-3 max-w-lg text-sm leading-7 text-muted-foreground">
            با تکمیل این اطلاعات به ما کمک می‌کنی تا در انتخاب اتاق و پیدا کردن
            هم‌اتاقی مناسب، پیشنهادهای بهتری بهت ارائه بدیم.
          </p>
        </div>

        <CompleteProfileForm />
      </div>
    </main>
  );
}