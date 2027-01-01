
import { LoaderCircle } from "lucide-react";

export default function ChatLoading() {
  return (
    <div className="flex min-h-[400px] flex-1 flex-col items-center justify-center gap-3">
      <LoaderCircle
        size={30}
        className="animate-spin text-primary"
      />

      <p className="text-xs text-muted-foreground">
        در حال دریافت اطلاعات گفت‌وگوی اتاق...
      </p>
    </div>
  );
}
