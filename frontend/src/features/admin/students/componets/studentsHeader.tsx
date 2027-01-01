
import { Plus } from "lucide-react";

interface StudentsHeaderProps {
  onCreate: () => void;
}

export default function StudentsHeader({
  onCreate,
}: StudentsHeaderProps) {
  return (
    <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
      <div>
        <span className="text-xs font-medium text-primary">
          مدیریت کاربران
        </span>
        <h1 className="mt-2 text-2xl font-bold text-foreground">
          مدیریت دانشجویان
        </h1>
        <p className="mt-2 text-sm text-muted-foreground">
          مشاهده و مدیریت اطلاعات، پروفایل و وضعیت اسکان دانشجویان.
        </p>
      </div>

      <button
        type="button"
        onClick={onCreate}
        className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-primary px-4 text-sm font-medium text-white transition hover:opacity-90"
      >
        <Plus size={18} />
        افزودن دانشجو
      </button>
    </div>
  );
}
