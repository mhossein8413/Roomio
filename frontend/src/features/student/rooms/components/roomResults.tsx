import { AlertCircle, LoaderCircle } from "lucide-react";
import ResultsToolbar from "./resultsToolbar";
import ActiveFilters from "./activeFilters";
import RoomCard from "./roomCard";
import EmptyState from "./emptyState";
import type { Room, RoomFiltersState, RoomSortOption, RoomView } from "../types/room.types";
import { toPersianNumber } from "../utils/room.utils";

interface RoomResultsProps {
  rooms: Room[];
  filters: RoomFiltersState;
  updateFilter: <K extends keyof RoomFiltersState>(key: K, value: RoomFiltersState[K]) => void;
  clearFilters: () => void;
  sortBy: RoomSortOption;
  setSortBy: (value: RoomSortOption) => void;
  view: RoomView;
  setView: (value: RoomView) => void;
  isTransferMode: boolean;
  isLoading: boolean;
  error: string | null;
  count: number;
  page: number;
  totalPages: number;
  onPageChange: (page: number) => void;
}

export default function RoomResults(props: RoomResultsProps) {
  const { rooms, filters, updateFilter, clearFilters, sortBy, setSortBy, view, setView, isTransferMode, isLoading, error, count, page, totalPages, onPageChange } = props;

  return (
    <section className="min-w-0 space-y-5">
      <ResultsToolbar count={count} sortBy={sortBy} setSortBy={setSortBy} view={view} setView={setView} />
      <ActiveFilters filters={filters} updateFilter={updateFilter} />

      {error ? (
        <div role="alert" className="flex items-start gap-3 rounded-xl border border-red-500/20 bg-red-500/5 p-4 text-sm text-red-600">
          <AlertCircle size={18} className="mt-0.5 shrink-0" />
          <div><p className="font-semibold">دریافت اتاق‌ها ناموفق بود</p><p className="mt-1">{error}</p></div>
        </div>
      ) : isLoading ? (
        <div className="flex min-h-64 items-center justify-center gap-3 text-sm text-muted-foreground" aria-live="polite">
          <LoaderCircle size={20} className="animate-spin text-primary" /> در حال دریافت اتاق‌ها...
        </div>
      ) : rooms.length > 0 ? (
        <>
          <div className={`grid gap-4 ${view === "grid" ? "grid-cols-1 xl:grid-cols-2" : "grid-cols-1"}`}>
            {rooms.map((room) => <RoomCard key={room.id} room={room} view={view} isTransferMode={isTransferMode} />)}
          </div>
          {totalPages > 1 && (
            <nav aria-label="صفحه‌بندی نتایج" className="flex flex-wrap items-center justify-center gap-3 pt-2">
              <button type="button" disabled={page <= 1 || isLoading} onClick={() => onPageChange(page - 1)} className="rounded-lg border border-border px-4 py-2 text-xs disabled:cursor-not-allowed disabled:opacity-40">قبلی</button>
              <span className="text-xs text-muted-foreground">صفحه {toPersianNumber(page)} از {toPersianNumber(totalPages)}</span>
              <button type="button" disabled={page >= totalPages || isLoading} onClick={() => onPageChange(page + 1)} className="rounded-lg border border-border px-4 py-2 text-xs disabled:cursor-not-allowed disabled:opacity-40">بعدی</button>
            </nav>
          )}
        </>
      ) : <EmptyState onClear={clearFilters} />}
    </section>
  );
}
