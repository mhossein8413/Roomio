import type { TransferStatus } from "../types/transfer.types";

interface Props {
  status: TransferStatus;
}

const statusConfig: Record<
  TransferStatus,
  { label: string; className: string }
> = {
  pending: {
    label: "در انتظار بررسی",
    className: "bg-amber-100 text-amber-700",
  },
  approved: {
    label: "تأیید شده",
    className: "bg-green-100 text-green-700",
  },
  rejected: {
    label: "رد شده",
    className: "bg-red-100 text-red-700",
  },
};

export default function TransferStatusBadge({ status }: Props) {
  const config = statusConfig[status];

  return (
    <span
      className={`inline-flex rounded-lg px-3 py-1.5 text-xs font-medium ${config.className}`}
    >
      {config.label}
    </span>
  );
}