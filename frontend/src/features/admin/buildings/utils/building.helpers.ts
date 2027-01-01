
import type { Room, RoomStatus } from "../types/building.types";

export const roomStatusLabels: Record<RoomStatus, string> = {
  available: "دارای ظرفیت",
  full: "تکمیل ظرفیت",
  maintenance: "در حال تعمیر",
};

export const roomStatusClasses: Record<RoomStatus, string> = {
  available: "bg-emerald-500/10 text-emerald-600",
  full: "bg-blue-500/10 text-blue-600",
  maintenance: "bg-orange-500/10 text-orange-600",
};

export interface BuildingStats {
  roomCount: number;
  totalCapacity: number;
  occupiedBeds: number;
  occupancyRate: number;
}

export function getBuildingStats(rooms: Room[]): BuildingStats {
  const totalCapacity = rooms.reduce(
    (total, room) => total + room.capacity,
    0,
  );

  const occupiedBeds = rooms.reduce(
    (total, room) => total + room.occupied,
    0,
  );

  return {
    roomCount: rooms.length,
    totalCapacity,
    occupiedBeds,
    occupancyRate:
      totalCapacity > 0
        ? Math.round((occupiedBeds / totalCapacity) * 100)
        : 0,
  };
}

export function filterRooms(
  rooms: Room[],
  search: string,
  floorFilter: string,
  statusFilter: string,
): Room[] {
  return rooms.filter((room) => {
    const matchesSearch = room.number
      .toLowerCase()
      .includes(search.trim().toLowerCase());

    const matchesFloor =
      floorFilter === "all" || room.floor === Number(floorFilter);

    const matchesStatus =
      statusFilter === "all" || room.status === statusFilter;

    return matchesSearch && matchesFloor && matchesStatus;
  });
}
