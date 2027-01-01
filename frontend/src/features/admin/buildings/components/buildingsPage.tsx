
"use client";

import {
  Building2,
  CheckCircle2,
  Plus,
  X,
} from "lucide-react";

import { useBuildings } from "../hooks/useBuildings";

import BuildingList from "./buildingList";
import BuildingOverview from "./buildingOverview";
import RoomFilters from "./roomFilters";
import RoomTable from "./roomTable";
import BuildingFormDialog from "./buildingFormDialog";
import RoomFormDialog from "./roomFormDialog";

export default function BuildingsPage() {
  const {
    buildings,
    rooms,
    selectedBuilding,
    selectedBuildingId,
    buildingRooms,
    filteredRooms,
    stats,
    loadingBlocks,
    loadingRooms,
    saving,

    search,
    setSearch,
    floorFilter,
    setFloorFilter,
    statusFilter,
    setStatusFilter,

    showBuildingDialog,
    showRoomDialog,
    editingBuilding,
    editingRoom,
    notice,
    setNotice,

    selectBuilding,
    openCreateBuilding,
    openEditBuilding,
    closeBuildingDialog,
    saveBuilding,
    deleteBuilding,

    openCreateRoom,
    openEditRoom,
    closeRoomDialog,
    saveRoom,
    deleteRoom,
  } = useBuildings();

  return (
    <div className="mx-auto w-full max-w-[1600px] space-y-6">
           {loadingBlocks && <div className="rounded-xl border border-border bg-card p-5 text-sm text-muted-foreground">در حال دریافت اطلاعات بلوک‌ها...</div>}

      {/* Page Header */}
      <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <span className="text-xs font-medium text-primary">
            مدیریت فضاها
          </span>

          <h2 className="mt-2 text-2xl font-bold text-foreground">
            ساختمان‌ها و اتاق‌ها
          </h2>

          <p className="mt-2 text-sm text-muted-foreground">
            ساختمان‌ها، اتاق‌ها، ظرفیت و وضعیت تخت‌ها را مدیریت کنید.
          </p>
        </div>

        <button
          type="button"
          onClick={openCreateBuilding}
          className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-primary px-4 text-sm font-medium text-white transition hover:opacity-90"
        >
          <Plus size={18} />
          ساختمان جدید
        </button>
      </section>

      {/* Main Content */}
      {loadingBlocks ? null : buildings.length === 0 || !selectedBuilding ? (
        <div className="rounded-2xl border border-border bg-card p-10 text-center">
          <Building2
            className="mx-auto text-muted-foreground"
            size={40}
          />

          <h3 className="mt-4 font-bold text-foreground">
            هنوز ساختمانی ثبت نشده است
          </h3>

          <p className="mt-2 text-sm text-muted-foreground">
            برای شروع، اولین ساختمان خوابگاه را اضافه کنید.
          </p>

          <button
            type="button"
            onClick={openCreateBuilding}
            className="mt-5 inline-flex h-11 items-center gap-2 rounded-xl bg-primary px-5 text-sm font-medium text-white transition hover:opacity-90"
          >
            <Plus size={18} />
            افزودن ساختمان
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 items-start gap-5 xl:grid-cols-[280px_minmax(0,1fr)]">

          {/* Buildings Sidebar */}
          <BuildingList
            buildings={buildings}
            rooms={rooms}
            selectedBuildingId={selectedBuildingId}
            onSelect={selectBuilding}
            onCreate={openCreateBuilding}
          />

          {/* Selected Building Content */}
          <section className="min-w-0 space-y-5">

            <BuildingOverview
              building={selectedBuilding}
              stats={stats}
              onEdit={() => openEditBuilding(selectedBuilding)}
              onDelete={() => deleteBuilding(selectedBuilding)}
              onCreateRoom={openCreateRoom}
            />

            <div className="overflow-hidden rounded-2xl border border-border bg-card">

              <RoomFilters
                search={search}
                floorFilter={floorFilter}
                statusFilter={statusFilter}
                floorCount={selectedBuilding.floors}
                onSearchChange={setSearch}
                onFloorChange={setFloorFilter}
                onStatusChange={setStatusFilter}
              />

              <RoomTable
                rooms={filteredRooms}
                totalRooms={buildingRooms.length}
                onEdit={openEditRoom}
                onDelete={deleteRoom}
                onCreate={openCreateRoom}
                loading ={loadingRooms}
              />

            </div>
          </section>
        </div>
      )}


{/* Building Dialog */}
{showBuildingDialog && (
  <BuildingFormDialog
    key={editingBuilding?.id ?? "new-building"}
    building={editingBuilding}
    onClose={closeBuildingDialog}
    onSubmit={saveBuilding}
    saving={saving}
  />
)}

{/* Room Dialog */}
{showRoomDialog && selectedBuilding && (
  <RoomFormDialog
    key={editingRoom?.id ?? "new-room"}
    room={editingRoom}
    buildingName={selectedBuilding.name}
    floorCount={selectedBuilding.floors}
    onClose={closeRoomDialog}
    onSubmit={saveRoom}
    saving={saving}
  />
)}


      {/* Notification */}
      {notice && (
        <div
          role="status"
          className="fixed bottom-5 left-5 z-120 flex max-w-[calc(100%-40px)] items-center gap-3 rounded-xl border border-border bg-card px-4 py-3 text-sm text-foreground shadow-xl"
        >
          <CheckCircle2
            size={19}
            className="shrink-0 text-emerald-600"
          />

          {notice}

          <button
            type="button"
            onClick={() => setNotice("")}
            aria-label="بستن پیام"
            className="mr-2 text-muted-foreground transition hover:text-foreground"
          >
            <X size={16} />
          </button>
        </div>
      )}

    </div>
  );
}
