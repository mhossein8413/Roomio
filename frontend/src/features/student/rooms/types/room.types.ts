export type RoomAvailabilityStatus = "available" | "partial" | "full";
export type RoomView = "grid" | "list";
export type RoomSortOption = "newest" | "floor" | "capacity";

export interface RoomFiltersState {
  search: string;
  building: string;
  floor: string;
  capacity: number | null;
  status: RoomAvailabilityStatus | "all";
  balcony: boolean;
  privateBath: boolean;
}

export interface RoomAmenity {
  id: number;
  code: string;
  name: string;
}

export interface RoomAiMatching {
  roomCompatibilityPercent: number;
  roommateCompatibilityPercents: number[];
}

export interface RoomBed {
  id: number;
  bed_number: string;
  status: string;
}

export interface Room {
  id: number;
  block_id: number;
  organization_id: number;
  building: string;
  room_number: string;
  floor_number: number;
  area_sqm: number;
  facilities: string[];
  capacity: number;
  occupied_beds: number;
  pending_beds: number;
  available_beds: number;
  availability_status: RoomAvailabilityStatus;
  balcony: boolean;
  privateBath: boolean;
  amenities: RoomAmenity[];
  aiMatching: RoomAiMatching | null;
}

export interface RoomListParams {
  search?: string;
  building?: string;
  floor?: number;
  capacity?: number;
  status?: RoomAvailabilityStatus;
  balcony?: boolean;
  private_bath?: boolean;
  sort_by?: RoomSortOption;
  page: number;
  page_size: number;
}

export interface RoomListResponse {
  success: boolean;
  message: string;
  code: string;
  count: number;
  page: number;
  page_size: number;
  total_pages: number;
  next_page: number | null;
  previous_page: number | null;
  rooms: Room[];
}


export interface BlockOption {
  id: number;
  name: string;
  floors: number;
}

export interface BlockOptionsResponse {
  success: boolean;
  message: string;
  code: string;
  count: number;
  blocks: BlockOption[];
}


