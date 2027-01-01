export interface DashboardCountGroup {
  total: number;
  active?: number;
  verified?: number;
  blocked?: number;
  pending_verification?: number;
  revoked?: number;
}
export interface OrganizationDashboard {
  organization: { id: number; name: string; type: string; is_active: boolean };
  students: {
    total_registered: number; verified: number; active: number; blocked: number;
    pending_verification: number; revoked: number;
  };
  infrastructure: {
    blocks: DashboardCountGroup;
    rooms: DashboardCountGroup;
    beds: DashboardCountGroup & { occupied: number; available: number; occupancy_rate_percent: number };
  };
  reservations: { total: number; pending: number; approved: number; rejected: number; cancelled: number; completed: number };
  relocation_requests: { total: number; pending: number; waiting_for_student: number; approved: number; rejected: number; cancelled: number };
  reviews: { pending_room: number; pending_student: number; pending_total: number; published_room_count: number; published_room_average_rating: number };
  tasks: { total: number; pending: number; in_progress: number; open: number; overdue: number };
}
export interface OrganizationDashboardResponse {
  success: boolean;
  code: string;
  dashboard: OrganizationDashboard;
}
