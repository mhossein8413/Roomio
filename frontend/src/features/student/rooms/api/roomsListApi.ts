
import { apiClient } from "@/src/lib/api/client";
import { ROOMS_ENDPOINTS } from "./constants";

import type {
  RoomListResponse,
  RoomListParams,
  BlockOptionsResponse,
} from "../types/room.types";

export const roomsApi = {
  async list(params: RoomListParams): Promise<RoomListResponse> {
    const { data } = await apiClient.get<RoomListResponse>(
      ROOMS_ENDPOINTS.rooms,
      {
        params: {
          ...(params.search?.trim()
            ? { search: params.search.trim() }
            : {}),

          ...(params.building?.trim()
            ? { building: params.building.trim() }
            : {}),

          ...(params.floor !== undefined
            ? { floor: params.floor }
            : {}),

          ...(params.capacity !== undefined
            ? { capacity: params.capacity }
            : {}),

          ...(params.status !== undefined
            ? { status: params.status }
            : {}),

          ...(params.balcony !== undefined
            ? { balcony: params.balcony }
            : {}),

          ...(params.private_bath !== undefined
            ? { private_bath: params.private_bath }
            : {}),

          ...(params.sort_by
            ? { sort_by: params.sort_by }
            : {}),

          page: params.page,
          page_size: params.page_size,
        },
      }
    );

    if (!data || !Array.isArray(data.rooms)) {
      throw new Error(
        "ساختار پاسخ فهرست اتاق‌ها معتبر نیست."
      );
    }

    return data;
  },

  async blockOptions(
    organizationId: number
  ): Promise<BlockOptionsResponse> {
    const { data } = await apiClient.get<BlockOptionsResponse>(
      ROOMS_ENDPOINTS.blockOptions(organizationId)
    );

    if (!data || !Array.isArray(data.blocks)) {
      throw new Error(
        "ساختار پاسخ گزینه‌های بلوک معتبر نیست."
      );
    }

    return data;
  },
};
