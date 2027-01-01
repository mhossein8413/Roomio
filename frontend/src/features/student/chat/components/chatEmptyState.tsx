
import { MessagesSquare } from "lucide-react";

export default function ChatEmptyState() {
  return (
    <div className="flex flex-1 flex-col items-center justify-center px-5 py-16 text-center">
      <div className="mb-4 grid size-16 place-items-center rounded-2xl bg-primary/10 text-primary">
        <MessagesSquare size={30} />
      </div>

      <h3 className="text-sm font-bold text-foreground">
        هنوز پیامی ارسال نشده!
      </h3>

      <p className="mt-2 max-w-xs text-xs leading-7 text-muted-foreground">
        اینجا محل گفت‌وگوی مشترک اعضای اتاق شماست.
        اولین پیام را ارسال کنید و گفت‌وگو را شروع کنید.
      </p>
    </div>
  );
}
