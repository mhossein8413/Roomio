import { apiClient } from "@/src/lib/api/client";
import { useAuthStore } from "@/src/features/auth/contexts/authContext";
import { BUILDING_ENDPOINTS } from "./constants";
import type {
  Building,
  Room,
  BlocksResponse,
  RoomsResponse,
  CreateBuildingPayload,
  UpdateBuildingPayload,
  RoomPayload,
} from "../types/building.types";

type Envelope<T> = {
  success: boolean;
  block?: T;
  room?: T;
};

const getOrganizationId = (): number => {
  const id = useAuthStore.getState().organization?.id;
  if (id === undefined || id === null ) {
    throw new Error("اطلاعات سازمان در دسترس نیست.");
  }
  return Number(id);
};

export const buildingsApi = {
  async listBlocks(): Promise<Building[]> {
    const { data } = await apiClient.get<BlocksResponse>(
      BUILDING_ENDPOINTS.blocks(getOrganizationId()),
    );
    if (!Array.isArray(data?.blocks)) {
      throw new Error("پاسخ فهرست بلوک‌ها معتبر نیست.");
    }
    return data.blocks;
  },

  async getBlock(id: string): Promise<Building> {
    const { data } = await apiClient.get<Envelope<Building>>(
      BUILDING_ENDPOINTS.block(getOrganizationId(), id),
    );
    if (!data?.block) {
      throw new Error("پاسخ جزئیات بلوک معتبر نیست.");
    }

    return data.block;
  },

  async createBlock(payload: CreateBuildingPayload): Promise<Building> {
    const { data } = await apiClient.post<Envelope<Building>>(
      BUILDING_ENDPOINTS.blocks(getOrganizationId()),
      payload,
    );
    if (!data?.block) {
      throw new Error("پاسخ ایجاد بلوک معتبر نیست.");
    }
    return data.block;
  },

  async updateBlock(
    id: string,
    payload: UpdateBuildingPayload,
  ): Promise<Building> {
    const { data } = await apiClient.patch<Envelope<Building>>(
      BUILDING_ENDPOINTS.block(getOrganizationId(), id),
      payload,
    );
    if (!data?.block) {
      throw new Error("پاسخ ویرایش بلوک معتبر نیست.");
    }
    return data.block;
  },

  async deleteBlock(id: string): Promise<unknown> {
    const { data } = await apiClient.delete(
      BUILDING_ENDPOINTS.block(getOrganizationId(), id),
    );
    return data;
  },

  async listRooms(blockId: string): Promise<Room[]> {
    const { data } = await apiClient.get<RoomsResponse>(
      BUILDING_ENDPOINTS.rooms(getOrganizationId(), blockId),
    );
    if (!Array.isArray(data?.rooms)) {
      throw new Error("پاسخ فهرست اتاق‌ها معتبر نیست.");
    }
    return data.rooms;
  },

  async createRoom(blockId: string, payload: RoomPayload): Promise<Room> {
    const { data } = await apiClient.post<Envelope<Room>>(
      BUILDING_ENDPOINTS.rooms(getOrganizationId(), blockId),
      payload,
    );
    if (!data?.room) {
      throw new Error("پاسخ ایجاد اتاق معتبر نیست.");
    }
    return data.room;
  },

  async getRoom(blockId: string, id: string): Promise<Room> {
    const { data } = await apiClient.get<Envelope<Room>>(
      BUILDING_ENDPOINTS.room(getOrganizationId(), blockId, id),
    );
    if (!data?.room) {
      throw new Error("پاسخ جزئیات اتاق معتبر نیست.");
    }
    return data.room;
  },

  async updateRoom(
    blockId: string,
    id: string,
    payload: RoomPayload,
  ): Promise<Room> {
    const { data } = await apiClient.patch<Envelope<Room>>(
      BUILDING_ENDPOINTS.room(getOrganizationId(), blockId, id),
      payload,
    );
    if (!data?.room) {
      throw new Error("پاسخ ویرایش اتاق معتبر نیست.");
    }
    return data.room;
  },

  async deleteRoom(blockId: string, id: string): Promise<unknown> {
    const { data } = await apiClient.delete(
      BUILDING_ENDPOINTS.room(getOrganizationId(), blockId, id),
    );
    return data;
  },
};
