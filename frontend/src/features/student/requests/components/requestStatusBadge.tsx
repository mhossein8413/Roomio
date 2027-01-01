import type { RequestStatus } from "../types/request.types";
import { requestStatusMeta } from "../utils/request.utils";

export default function RequestStatusBadge({ status }: { status: RequestStatus }) {
  const meta = requestStatusMeta[status];

  return (
    <span className={`inline-flex items-center rounded-full px-3 py-1.5 text-xs font-semibold ${meta.className}`}>
      {meta.label}
    </span>
  );
}
