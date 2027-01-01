
import { ClipboardList } from "lucide-react";

import type { TransferRequest } from "../types/transfer.types";

import TransferCard from "./transferCard";

interface Props {
  transfers: TransferRequest[];
  onView: (transfer: TransferRequest) => void;
}

export default function TransferList({ transfers, onView }: Props) {
  if (!transfers.length) {
    return (
      <div className="py-16 text-center">
        <ClipboardList
          size={38}
          className="mx-auto text-muted-foreground"
        />

        <p className="mt-4 text-sm text-muted-foreground">
          درخواستی با این مشخصات پیدا نشد.
        </p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
      {transfers.map((transfer) => (
        <TransferCard
          key={transfer.id}
          transfer={transfer}
          onView={onView}
        />
      ))}
    </div>
  );
}
