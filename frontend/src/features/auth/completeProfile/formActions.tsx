export function FormActions({
  loading,
  onLogout,
}: {
  loading: boolean;
  onLogout: () => void;
}) {
  return (
    <div className="flex flex-col-reverse gap-3 pb-8 sm:flex-row">
      <button
        type="button"
        onClick={onLogout}
        className="rounded-xl border border-border px-6 py-3 text-sm font-medium text-foreground transition hover:bg-card-secondary"
      >
        خروج از حساب
      </button>

      <button
        type="submit"
        disabled={loading}
        className="flex-1 rounded-xl bg-primary px-6 py-3 text-sm font-bold text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {loading ? "در حال ثبت..." : "تکمیل ثبت‌نام و ورود به داشبورد"}
      </button>
    </div>
  );
}