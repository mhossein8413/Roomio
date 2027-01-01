
import { MessageSquareText } from "lucide-react";

export default function ReviewsEmptyState() {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-border bg-card px-5 py-14 text-center">
      <div className="mb-4 grid size-16 place-items-center rounded-2xl bg-primary/10 text-primary">
        <MessageSquareText size={30} />
      </div>

      <h3 className="text-sm font-bold text-foreground">
        نظری برای نمایش وجود ندارد
      </h3>

      <p className="mt-2 max-w-sm text-xs leading-7 text-muted-foreground">
        هنوز نظری درباره شما ثبت نشده یا با فیلتر انتخاب‌شده
        نظری پیدا نشد.
      </p>
    </div>
  );
}
