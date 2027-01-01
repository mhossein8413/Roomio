export type AIMatchKind = "room" | "student";
export interface AIAmenity { code: string | null; name: string | null; description: string | null }
export interface AIRoomMatch {
  id: number; roomNumber: string; buildingName: string; floor: number | null; area: number | null;
  capacity: number; occupiedBeds: number; pendingBeds: number; availableBeds: number;
  facilities: string[]; amenities: AIAmenity[]; compatibilityPercent: number; reason: string;
}
export interface AIStudentMatch {
  roomId: number; roomNumber: string; buildingName: string; compatibilityPercent: number; reason: string; matchLabel: string;
}
export interface AIMatchingMeta {
  roomsAnalyzed: number; roomsReturned: number; studentsAnalyzed: number;
  provider: string; model: string; generatedAt: string;
}
export interface AIMatchingResponse {
  success: true; message: string; code: string; organizationId: number;
  rooms: AIRoomMatch[]; students: AIStudentMatch[]; meta: AIMatchingMeta;
}
export type AIMatch = {
  id: string; kind: AIMatchKind; title: string; subtitle: string; score: number;
  traits: string[]; description: string; facts: Array<{label:string;value:string}>; initials?: string;
  roomId?: number;
};
export type AIRecommendation = { request: string; generatedAt: string; rooms: AIMatch[]; students: AIMatch[]; meta: AIMatchingMeta };
