
"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { buildingsApi } from "../api/buildingsApi";
import type {
  Building,
  BuildingFormValues,
  Room,
  RoomFormValues,
  CreateBuildingPayload,
  UpdateBuildingPayload,
  RoomPayload,
} from "../types/building.types";
import { filterRooms, getBuildingStats } from "../utils/building.helpers";

export function useBuildings() {
  const [buildings, setBuildings] = useState<Building[]>([]);
  const [rooms, setRooms] = useState<Room[]>([]);
  const [selectedBuildingId, setSelectedBuildingId] = useState("");
  const [loadingBlocks, setLoadingBlocks] = useState(true);
  const [loadingRooms,setLoadingRooms] =useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [floorFilter, setFloorFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [showBuildingDialog, setShowBuildingDialog] = useState(false);
  const [showRoomDialog, setShowRoomDialog] = useState(false);
  const [editingBuilding, setEditingBuilding] = useState<Building | null>(null);
  const [editingRoom, setEditingRoom] = useState<Room | null>(null);
  const [notice, setNotice] = useState("");

  const selectedBuilding = useMemo(
    () =>
      buildings.find(
        (building) => building.id === selectedBuildingId,
      ) ?? null,
    [buildings, selectedBuildingId],
  );

  const buildingRooms = useMemo(
    () =>
      rooms.filter(
        (room) => room.buildingId === selectedBuildingId,
      ),
    [rooms, selectedBuildingId],
  );

  const filteredRooms = useMemo(
    () => filterRooms(buildingRooms, search, floorFilter, statusFilter),
    [buildingRooms, search, floorFilter, statusFilter],
  );

  const stats = useMemo(
    () => getBuildingStats(buildingRooms),
    [buildingRooms],
  );

  // دریافت بلوک‌ها
  const loadBlocks = useCallback(async () => {
        setLoadingBlocks(true);
    setError("");
    try {
      const result = await buildingsApi.listBlocks();

      setBuildings(result);

      setSelectedBuildingId((current) =>
        result.some((building) => building.id === current)
          ? current
          : result[0]?.id ?? "",
      );

      setError("");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "دریافت بلوک‌ها ناموفق بود.",
      );
    } finally {
      setLoadingBlocks(false);
    }
  }, []);

  // دریافت اتاق‌های یک بلوک
  const loadRooms = useCallback(async (blockId: string) => {
    if (!blockId) return;

    try {
      const result = await buildingsApi.listRooms(blockId);

      setRooms((current) => [
        ...current.filter(
          (room) => room.buildingId !== blockId,
        ),
        ...result,
      ]);

      setError("");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "دریافت اتاق‌ها ناموفق بود.",
      );
    } finally {
      setLoadingRooms(false)
    }
  }, []);

  // بارگذاری اولیه بلوک‌ها
  useEffect(() => {
    let cancelled = false;

    buildingsApi
      .listBlocks()
      .then((result) => {
        if (cancelled) return;

        setBuildings(result);

        setSelectedBuildingId((current) =>
          result.some((building) => building.id === current)
            ? current
            : result[0]?.id ?? "",
        );

        setError("");
      })
      .catch((err: unknown) => {
        if (cancelled) return;

        setError(
          err instanceof Error
            ? err.message
            : "دریافت بلوک‌ها ناموفق بود.",
        );
      })
      .finally(() => {
        if (!cancelled) {
          setLoadingBlocks(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, []);

  // دریافت اتاق‌ها هنگام تغییر بلوک انتخاب‌شده
  useEffect(() => {
    if (!selectedBuildingId) return;

    let cancelled = false;

    buildingsApi
      .listRooms(selectedBuildingId)
      .then((result) => {
        if (cancelled) return;

        setRooms((current) => [
          ...current.filter(
            (room) => room.buildingId !== selectedBuildingId,
          ),
          ...result,
        ]);

        setError("");
      })
      .catch((err: unknown) => {
        if (cancelled) return;

        setError(
          err instanceof Error
            ? err.message
            : "دریافت اتاق‌ها ناموفق بود.",
        );
      }) .finally ( ()=>{
                if(!cancelled){
          setLoadingRooms(false)
        }
      }
      );

    return () => {
      cancelled = true;
    };
  }, [selectedBuildingId]);

  // انتخاب بلوک
  const selectBuilding = (id: string) => {
    setSelectedBuildingId(id);
    setSearch("");
    setFloorFilter("all");
    setStatusFilter("all");
  };

  // ایجاد بلوک
  const openCreateBuilding = () => {
    setEditingBuilding(null);
    setShowBuildingDialog(true);
  };

  // ویرایش بلوک
  const openEditBuilding = (building: Building) => {
    setEditingBuilding(building);
    setShowBuildingDialog(true);
  };

  const closeBuildingDialog = () => {
    setShowBuildingDialog(false);
    setEditingBuilding(null);
  };

  const saveBuilding = async (values: BuildingFormValues) => {
    setSaving(true);
    setError("");

    try {
      if (editingBuilding) {
        const payload: UpdateBuildingPayload = {
          name: values.name,
          code: values.code,
          floors: values.floors,
          description: values.description,
        };

        await buildingsApi.updateBlock(
          editingBuilding.id,
          payload,
        );

        setNotice("اطلاعات بلوک ویرایش شد.");
      } else {
        if (!values.gender) {
          throw new Error("جنسیت بلوک را انتخاب کنید.");
        }

        const payload: CreateBuildingPayload = {
          name: values.name,
          code: values.code,
          floors: values.floors,
          gender: values.gender,
          description: values.description,
        };

        const created = await buildingsApi.createBlock(payload);

        setSelectedBuildingId(created.id);
        setNotice("بلوک جدید ثبت شد.");
      }

      closeBuildingDialog();
      await loadBlocks();
    } catch (err) {
      const message =
        err instanceof Error
          ? err.message
          : "ذخیره بلوک ناموفق بود.";

      setError(message);
      setNotice(message);
    } finally {
      setSaving(false);
    }
  };

  // غیرفعال‌سازی بلوک
  const deleteBuilding = async (building: Building) => {
    if (
      !window.confirm(
        `آیا از غیرفعال‌سازی ${building.name} مطمئن هستید؟`,
      )
    ) {
      return;
    }

    setSaving(true);

    try {
      await buildingsApi.deleteBlock(building.id);

      if (selectedBuildingId === building.id) {
        setSelectedBuildingId("");

        setRooms((current) =>
          current.filter(
            (room) => room.buildingId !== building.id,
          ),
        );
      }

      await loadBlocks();

      setNotice("بلوک غیرفعال شد.");
    } catch (err) {
      setNotice(
        err instanceof Error
          ? err.message
          : "غیرفعال‌سازی بلوک ناموفق بود.",
      );
    } finally {
      setSaving(false);
    }
  };

  // ایجاد اتاق
  const openCreateRoom = () => {
    if (!selectedBuilding) return;

    setEditingRoom(null);
    setShowRoomDialog(true);
  };

  // ویرایش اتاق
  const openEditRoom = (room: Room) => {
    setEditingRoom(room);
    setShowRoomDialog(true);
  };

  const closeRoomDialog = () => {
    setShowRoomDialog(false);
    setEditingRoom(null);
  };

  const saveRoom = async (values: RoomFormValues) => {
    if (!selectedBuilding) return;

    setSaving(true);

    try {
      const payload: RoomPayload = {
        number: values.number,
        floor: values.floor,
        capacity: values.capacity,
        facilities: values.facilities,
        status: values.status,
        description: values.description,
        area: values.area,
        balcony: values.balcony,
        privateBath: values.privateBath,
      };

      if (editingRoom) {
        await buildingsApi.updateRoom(
          selectedBuilding.id,
          editingRoom.id,
          payload,
        );

        setNotice("اطلاعات اتاق ویرایش شد.");
      } else {
        await buildingsApi.createRoom(
          selectedBuilding.id,
          payload,
        );

        setNotice("اتاق جدید ثبت شد.");
      }

      closeRoomDialog();

      await Promise.all([
        loadRooms(selectedBuilding.id),
        loadBlocks(),
      ]);
    } catch (err) {
      setNotice(
        err instanceof Error
          ? err.message
          : "ذخیره اتاق ناموفق بود.",
      );
    } finally {
      setSaving(false);
    }
  };

  // غیرفعال‌سازی اتاق
  const deleteRoom = async (room: Room) => {
    if (
      !selectedBuilding ||
      !window.confirm(
        `آیا اتاق ${room.number} غیرفعال شود؟`,
      )
    ) {
      return;
    }

    setSaving(true);

    try {
      await buildingsApi.deleteRoom(
        selectedBuilding.id,
        room.id,
      );

      await Promise.all([
        loadRooms(selectedBuilding.id),
        loadBlocks(),
      ]);

      setNotice("اتاق غیرفعال شد.");
    } catch (err) {
      setNotice(
        err instanceof Error
          ? err.message
          : "غیرفعال‌سازی اتاق ناموفق بود.",
      );
    } finally {
      setSaving(false);
    }
  };

  return {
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
    error,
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
    refresh: loadBlocks,
  };
}
