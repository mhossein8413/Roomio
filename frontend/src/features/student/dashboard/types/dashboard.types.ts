export interface CurrentUserResponse {
  success: boolean;
  user: { id: number; first_name: string; last_name: string; full_name: string; email: string; role: string };
}
export interface CurrentRoomResponse {
  success: boolean;
  reservation: { id: number; status: string; start_date: string; end_date: string | null };
  room: { id: number; room_number: string; floor_number: number | null; building: { id: number; name: string }; organization: { id: number; name: string }; capacity: number; occupied_beds: number };
  bed: { id: number; bed_number: string };
  stay: { started_on: string; days: number };
  room_rating: { count: number; average: number };
  roommates: Array<{ id?: number; full_name?: string; first_name?: string; last_name?: string }>;
}
export interface StudentDashboard {
  student: { name: string; email: string };
  residence: {
    status: string; room_number: string; building: string; floor: string; wing: string;
    bed: string; bed_position: string; roommates_count: number; room_rating: number;
    room_rating_count: number; start_date: string; stay_days: number; organization: string;
    capacity: number; occupied_beds: number;
  } | null;
}
