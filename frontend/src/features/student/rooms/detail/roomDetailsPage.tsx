"use client";

import { useMemo, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";

import { RoomHeader } from "./components/roomHeader";
import { RoomViewer } from "./components/roomViewer";
import { BedPicker } from "./components/bedPicker";
import { RoomFacts } from "./components/roomFacts";
import { RoomAbout } from "./components/roomAbout";
import { RoomReviews } from "./components/roomReviews";
import { RoomDialog } from "./components/roomDialog";
import { StudentProfile } from "./components/studentProfile";
import { BedConfirm } from "./components/bedConfirm";
import { NewTransferRequestDialog } from "./components/newTransferRequestDialog";
import { statusInfo } from "./data/statusInfo";
import { useRoomDetails } from "./hooks/useRoomDetails";
import { configurations } from "./data/configurations";

import type {
  RoomMeta,
  RoomDetailTab,
  Bed,
  BedStatus,
} from "./types/types";

type DialogType = "none" | "student" | "confirm";

export default function RoomDetailPage() {
  const params = useParams<{ roomId: string }>();
  const searchParams = useSearchParams();
  const roomId = Number(params.roomId);

  const {
    room: roomData,
    beds: backendBeds,
    roommates,
    reviews,
    reviewStats,
    loading,
    error,
    refresh,

    reservationLoading,
    reservationError,
    reserveBed,

    relocationRequests,
    relocationActionLoading,
    relocationActionError,
    createRelocationRequest,
  } = useRoomDetails(Number.isInteger(roomId) && roomId > 0 ? roomId : null);

  const isTransferMode = searchParams.get("intent") === "transfer";

  const [selectedBedId, setSelectedBedId] = useState<number | null>(null);
  const [configurationId, setConfigurationId] = useState<string | null>(null);
  const [tab, setTab] = useState<RoomDetailTab>("overview");
  const [zoom, setZoom] = useState(1);
  const [dialog, setDialog] = useState<DialogType>("none");
  const [transferDialogOpen, setTransferDialogOpen] = useState(false);
  const [saved, setSaved] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const initialConfiguration = useMemo(() => {
    if (!roomData) return configurations[0];
    return (
      configurations.find((config) => config.capacity >= roomData.capacity) ??
      configurations[0]
    );
  }, [roomData]);

  const activeConfiguration = useMemo(() => {
    if (configurationId === null) return initialConfiguration;
    return (
      configurations.find((config) => config.id === configurationId) ??
      initialConfiguration
    );
  }, [configurationId, initialConfiguration]);

  const beds = useMemo<Bed[]>(() => {
    return backendBeds.map((bed) => {
      const status = String(bed.status).toLowerCase() as BedStatus;
      return {
        ...bed,
        status,
        label: `تخت ${bed.bed_number}`,
        name: bed.student?.fullName ?? "",
        major: bed.student?.major ?? bed.description ?? "",
        photo: bed.student?.profileImage ?? null,
        color: statusInfo[status]?.color ?? "#699488",
      };
    });
  }, [backendBeds]);

  // تخت‌هایی که درخواست جابه‌جایی فعال دارند، دوباره قابل درخواست نیستند.
  const blockedBedIds = useMemo(() => {
    const activeStatuses = new Set([
      "waiting_student",
      "pending",
      "pending_admin",
    ]);

    return (relocationRequests?.requests ?? [])
      .filter((request) => activeStatuses.has(String(request.status).toLowerCase()))
      .map((request) => request.targetLocation?.bedId)
      .filter((id): id is number => typeof id === "number");
  }, [relocationRequests]);

  const displayedBeds = useMemo<Bed[]>(() => {
    return beds.map((bed) => {
      if (blockedBedIds.includes(bed.id)) {
        return {
          ...bed,
          status: "pending",
          label: "درخواست در حال بررسی",
          major: "این تخت درخواست فعال دارد.",
        };
      }
      return bed;
    });
  }, [beds, blockedBedIds]);

  const selectedBed = useMemo(() => {
    return (
      displayedBeds.find((bed) => bed.id === selectedBedId) ??
      displayedBeds.find((bed) => bed.status === "available") ??
      displayedBeds.find((bed) => bed.status === "occupied") ??
      displayedBeds[0]
    );
  }, [displayedBeds, selectedBedId]);

  const selectedRoommate = useMemo(() => {
    if (!selectedBed?.student) return null;
    return (
      roommates.find((roommate) => roommate.id === selectedBed.student?.id) ??
      null
    );
  }, [roommates, selectedBed]);

  const selected = selectedBed?.id ?? null;

  const meta: RoomMeta | null = useMemo(() => {
    if (!roomData) return null;

    const genderLabels: Record<string, string> = {
      MALE: "ویژه دانشجویان پسر",
      FEMALE: "ویژه دانشجویان دختر",
      MIXED: "مشترک",
      male: "ویژه دانشجویان پسر",
      female: "ویژه دانشجویان دختر",
      mixed: "مشترک",
    };

    const updatedDate = roomData.updated_at
      ? new Date(roomData.updated_at)
      : null;

    return {
      number: roomData.room_number,
      building: roomData.buildingName,
      floor: `طبقه ${roomData.floor_number}`,
      side: "",
      genderLabel: genderLabels[roomData.gender] ?? roomData.gender,
      campus: roomData.organization_name,
      rating: reviewStats?.averageRating ?? roomData.rating ?? 0,
      ratingCount: reviewStats?.totalReviews ?? roomData.review_count ?? 0,
      updatedAt:
        updatedDate && !Number.isNaN(updatedDate.getTime())
          ? updatedDate.toLocaleDateString("fa-IR")
          : "-",
    };
  }, [roomData, reviewStats]);

  const handleBedSelect = (bed: Bed) => {
    if (isTransferMode) {
      // جابه‌جایی به تخت خالی یا تخت دارای ساکن امکان‌پذیر است.
      // تخت pending و غیرقابل‌استفاده نباید انتخاب شود.
      if (bed.status !== "available" && bed.status !== "occupied") return;
      setSelectedBedId(bed.id);
      return;
    }

    if (bed.status === "pending" || bed.status === "unavailable") return;

    setSelectedBedId(bed.id);

    if (bed.status === "occupied") {
      setDialog("student");
    } else if (bed.status === "available") {
      setDialog("confirm");
    }
  };

  const closeDialog = () => setDialog("none");

  const handleConfirmReservation = async () => {
    if (!selectedBed || selectedBed.status !== "available") return;

    setNotice(null);
    try {
      const result = await reserveBed({ bedId: selectedBed.id });
      setNotice(result.message || "درخواست رزرو با موفقیت ثبت شد.");
      closeDialog();
    } catch {
      // خطا از طریق reservationError داخل پنجره نمایش داده می‌شود.
    }
  };

  const handleCreateRequest = async (description: string) => {
    if (!selectedBed || !Number.isSafeInteger(roomId) || roomId <= 0) return;
    if (selectedBed.status !== "available" && selectedBed.status !== "occupied") {
      return;
    }

    setNotice(null);
    const result = await createRelocationRequest({
      roomId,
      requestedBedId: selectedBed.id,
      reason: description,
    });

    setTransferDialogOpen(false);
    setNotice(result.message || "درخواست جابه‌جایی با موفقیت ثبت شد.");
  };

  if (loading && !roomData) {
    return (
      <div className="content room-page mx-auto max-w-[1540px] pt-[23px]">
        <div className="flex min-h-[300px] items-center justify-center">
          <p className="text-sm text-muted-foreground">
            در حال دریافت اطلاعات اتاق...
          </p>
        </div>
      </div>
    );
  }

  if (error && !roomData) {
    return (
      <div className="content room-page mx-auto max-w-[1540px] pt-[23px]">
        <div className="flex min-h-[300px] flex-col items-center justify-center gap-4">
          <p className="text-sm text-destructive">{error}</p>
          <button
            type="button"
            onClick={() => void refresh()}
            className="rounded-lg border px-4 py-2 text-sm"
          >
            تلاش مجدد
          </button>
        </div>
      </div>
    );
  }

  if (!roomData || !meta || !activeConfiguration) {
    return (
      <div className="content room-page mx-auto max-w-[1540px] pt-[23px]">
        <div className="flex min-h-[300px] items-center justify-center">
          <p className="text-sm text-muted-foreground">
            اطلاعاتی برای این اتاق پیدا نشد.
          </p>
        </div>
      </div>
    );
  }

  const isStudentDialog = dialog === "student";

  return (
    <div className="content room-page mx-auto max-w-[1540px] pt-[23px]">
      <RoomHeader
        meta={meta}
        saved={saved}
        onToggleSave={() => setSaved((previous) => !previous)}
      />

      {isTransferMode && (
        <div className="mb-5 rounded-xl border border-primary/20 bg-primary/5 p-4">
          <h2 className="text-sm font-bold text-foreground">انتخاب تخت مقصد</h2>
          <p className="mt-1 text-xs leading-6 text-muted-foreground">
            تخت خالی یا تخت دارای ساکن را انتخاب کن. اگر تخت ساکن داشته باشد،
            درخواست ابتدا برای موافقت او ارسال می‌شود.
          </p>
        </div>
      )}

      {(error || notice) && (
        <div
          className={`mb-4 rounded-xl border p-3 ${
            error
              ? "border-destructive/20 bg-destructive/5"
              : "border-emerald-500/20 bg-emerald-500/5"
          }`}
        >
          <p className={`text-xs ${error ? "text-destructive" : "text-emerald-700"}`}>
            {error ?? notice}
          </p>
        </div>
      )}

      <div className="grid grid-cols-[minmax(0,1fr)_290px] items-stretch gap-[19px] max-[1200px]:grid-cols-[minmax(0,1fr)_265px] max-[1200px]:gap-[14px] max-[1020px]:grid-cols-1">
        <RoomViewer
          config={activeConfiguration}
          beds={displayedBeds}
          selected={selected}
          onSelect={handleBedSelect}
          zoom={zoom}
          setZoom={setZoom}
          configurations={configurations}
          configurationId={activeConfiguration.id}
          onConfigurationChange={setConfigurationId}
          roomNumber={roomData.room_number}
          area={roomData.area_sqm}
        />
        <BedPicker
          config={activeConfiguration}
          beds={displayedBeds}
          selected={selected}
          onSelect={handleBedSelect}
          reserved={selectedBed?.status === "pending"}
          onConfirm={() => setDialog("confirm")}
          isTransferMode={isTransferMode}
          onRequestTransfer={() => setTransferDialogOpen(true)}
        />
      </div>

      <RoomFacts room={roomData} meta={meta} />

      <div className="grid grid-cols-[minmax(0,1fr)_340px] items-start gap-[18px] max-[1200px]:grid-cols-[minmax(0,1fr)_290px] max-[1200px]:gap-[14px] max-[1020px]:grid-cols-1">
        <RoomAbout room={roomData} tab={tab} setTab={setTab} />
        <RoomReviews
          tab={tab}
          setTab={setTab}
          reviews={reviews}
          reviewStats={reviewStats}
        />
      </div>

      <div className="flex items-center justify-between px-0.5 pt-[22px] text-[8px] text-[var(--muted)] max-[580px]:flex-col max-[580px]:items-start max-[580px]:gap-2.5 max-[580px]:text-[7px]">
        <span className="flex items-center gap-1.5">
          <span className="text-[#70a18b]">✓</span>
          اطلاعات این اتاق توسط مدیریت خوابگاه تأیید شده است.
        </span>
        <span>آخرین به‌روزرسانی: {meta.updatedAt}</span>
      </div>

      {selectedBed && (
        <>
          <RoomDialog
            open={dialog !== "none"}
            drawer={isStudentDialog}
            onClose={closeDialog}
          >
            {isStudentDialog ? (
              <StudentProfile
                bed={selectedBed}
                roommate={selectedRoommate}
                selectedId={selectedBed.id}
                bunk={activeConfiguration.bunk}
                onClose={closeDialog}
              />
            ) : (
              <BedConfirm
                bed={selectedBed}
                selectedId={selectedBed.id}
                bunk={activeConfiguration.bunk}
                reserved={selectedBed.status === "pending"}
                loading={reservationLoading}
                error={reservationError}
                roomNumber={roomData.room_number}
                building={roomData.buildingName}
                floor={roomData.floor_number}
                onClose={closeDialog}
                onConfirm={() => void handleConfirmReservation()}
              />
            )}
          </RoomDialog>

          <NewTransferRequestDialog
            open={transferDialogOpen}
            bed={selectedBed}
            roomNumber={roomData.room_number}
            building={roomData.buildingName}
            loading={relocationActionLoading}
            error={relocationActionError}
            onClose={() => setTransferDialogOpen(false)}
            onSubmit={handleCreateRequest}
          />
        </>
      )}
    </div>
  );
}
