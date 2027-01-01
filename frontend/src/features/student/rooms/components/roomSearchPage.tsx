"use client";

import { useState } from "react";
import { Filter, X, ArrowLeftRight } from "lucide-react";
import { useSearchParams } from "next/navigation";

import SearchHero from "./searchHero";
import RoomFilters from "./roomFilters";
import RoomResults from "./roomResults";
import { useRoomFilters } from "../hooks/useRoomFilters";

export default function RoomSearchPage() {
  const searchParams = useSearchParams();

  const isTransferMode = searchParams.get("intent") === "transfer";

  const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);

  const {
    filters,
    updateFilter,
    clearFilters,
    activeFilterCount,

    rooms,
    blocks,
    blocksLoading,
    blocksError,
    refreshBlocks,

    page,
    totalPages,
    count,
    goToPage,

    isLoading,
    error,

    sortBy,
    setSortBy,

    view,
    setView,
  } = useRoomFilters();

  return (
    <div className="mx-auto w-full max-w-[1600px] space-y-6">
      {isTransferMode && (
        <div className="flex items-start gap-3 rounded-xl border border-primary/20 bg-primary/5 p-4">
          <ArrowLeftRight size={20} className="mt-0.5 shrink-0 text-primary" />

          <div>
            <h2 className="text-sm font-bold text-foreground">
              انتخاب اتاق برای جابه‌جایی
            </h2>

            <p className="mt-1 text-xs leading-6 text-muted-foreground">
              اتاق موردنظرت را انتخاب کن، سپس از صفحه جزئیات آن می‌توانی تخت
              مقصد و درخواست جابه‌جایی خودت را مشخص کنی.
            </p>
          </div>
        </div>
      )}

      <SearchHero
        search={filters.search}
        onSearchChange={(value) => updateFilter("search", value)}
        totalRooms={count}
        totalBuildings={blocks.length}
      />

      {/* Mobile filters button */}
      <button
        type="button"
        onClick={() => setMobileFiltersOpen((previous) => !previous)}
        aria-expanded={mobileFiltersOpen}
        className="flex w-full items-center justify-between rounded-xl border border-border bg-card px-4 py-3 text-sm font-semibold text-foreground lg:hidden"
      >
        <span className="flex items-center gap-2">
          <Filter size={17} className="text-primary" />
          فیلترهای جستجو
          {activeFilterCount > 0 && (
            <span className="flex h-5 min-w-5 items-center justify-center rounded-full bg-primary px-1 text-[10px] text-white">
              {activeFilterCount}
            </span>
          )}
        </span>

        {mobileFiltersOpen ? <X size={17} /> : <Filter size={17} />}
      </button>

      <div className="grid grid-cols-1 items-start gap-5 lg:grid-cols-[280px_minmax(0,1fr)] xl:gap-6">
        <RoomFilters
          filters={filters}
          blocks={blocks}
          blocksLoading={blocksLoading}
          blocksError={blocksError}
          refreshBlocks={refreshBlocks}
          updateFilter={updateFilter}
          clearFilters={clearFilters}
          activeFilterCount={activeFilterCount}
          resultCount={count}
          isMobileOpen={mobileFiltersOpen}
          onApply={() => setMobileFiltersOpen(false)}
        />

        <RoomResults
          rooms={rooms}
          filters={filters}
          updateFilter={updateFilter}
          clearFilters={clearFilters}
          sortBy={sortBy}
          setSortBy={setSortBy}
          view={view}
          setView={setView}
          isTransferMode={isTransferMode}
          isLoading={isLoading}
          error={error}
          count={count}
          page={page}
          totalPages={totalPages}
          onPageChange={goToPage}
        />
      </div>
    </div>
  );
}
