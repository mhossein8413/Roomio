import { apiClient } from "@/src/lib/api/client";
import { DASHBOARD_ENDPOINTS } from "../constants/dashboardEndpoints";
import type { CurrentRoomResponse, CurrentUserResponse, StudentDashboard } from "../types/dashboard.types";

export const dashboardApi = {
  async getOverview(): Promise<StudentDashboard> {
    const [meResponse, roomResponse] = await Promise.all([
      apiClient.get<CurrentUserResponse>(DASHBOARD_ENDPOINTS.me),
      apiClient.get<CurrentRoomResponse>(DASHBOARD_ENDPOINTS.currentRoom).catch((error: unknown) => {
        const status = (error as { response?: { status?: number } })?.response?.status;
        if (status === 404) return null;
        throw error;
      }),
    ]);
    const me = meResponse.data;
    if (!me?.success || !me.user) throw new Error("اطلاعات کاربر معتبر نیست.");
    if (me.user.role !== "STUDENT") throw new Error("این داشبورد فقط برای دانشجویان قابل استفاده است.");
    const current = roomResponse?.data;
    const room = current?.success ? current : null;
    return {
      student: { name: me.user.full_name || `${me.user.first_name} ${me.user.last_name}`.trim(), email: me.user.email || "" },
      residence: room ? {
        status: room.reservation.status, room_number: room.room.room_number,
        building: room.room.building.name, floor: room.room.floor_number == null ? "ثبت نشده" : String(room.room.floor_number),
        wing: "", bed: room.bed.bed_number, bed_position: "ثبت نشده",
        roommates_count: room.roommates?.length ?? 0, room_rating: room.room_rating?.average ?? 0,
        room_rating_count: room.room_rating?.count ?? 0, start_date: room.stay?.started_on ?? room.reservation.start_date,
        stay_days: room.stay?.days ?? 0, organization: room.room.organization.name,
        capacity: room.room.capacity, occupied_beds: room.room.occupied_beds,
      } : null,
    };
  },
};
