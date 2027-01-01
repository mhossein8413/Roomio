import { useRef } from "react";
import { X } from "lucide-react";
import { useModalBehavior } from "../hooks/useModalBehavior";

export function RoomDialog({
  open,
  drawer,
  onClose,
  children,
}: {
  open: boolean;
  drawer: boolean;
  onClose: () => void;
  children: React.ReactNode;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useModalBehavior(open, ref, onClose);
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-[100] grid place-items-center p-6 max-[580px]:p-3.5">
      <button
        className="absolute inset-0 border-0 bg-[#0c242b77] backdrop-blur-[6px]"
        aria-label="بستن جزئیات"
        onClick={onClose}
      />
      <div
        ref={ref}
        role="dialog"
        aria-modal="true"
        aria-labelledby="room-dialog-title"
        tabIndex={-1}
        className={`relative max-h-[calc(100dvh-48px)] overflow-auto rounded-[13px] border border-[var(--border)] bg-[var(--surface)] shadow-[0_30px_90px_#0a242733] outline-none ${
 drawer
 ? "absolute bottom-0 left-0 top-0 w-[min(420px,100%)] animate-[drawer-in_0.2s_ease] rounded-none border-y-0 border-l-0 pt-[65px]"
 : "w-[min(420px,100%)] p-[30px] text-center animate-[popup_0.2s_ease]"
 }`}
      >
        <button
          className="absolute left-[13px] top-[13px] grid h-[30px] w-[30px] place-items-center rounded-lg border-0 bg-[var(--surface-2)]"
          aria-label="بستن"
          onClick={onClose}
        >
          <X size={16} />
        </button>
        {children}
      </div>
    </div>
  );
}
