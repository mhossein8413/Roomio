import type { AIMatch, AIMatchingResponse } from "../types/ai.types";
import { AI_INTRODUCTION_MAX_LENGTH, AI_INTRODUCTION_MIN_LENGTH } from "../api/constant";
export const AI_REQUEST_MAX_LENGTH = AI_INTRODUCTION_MAX_LENGTH;
export function validateIntroduction(value: string): string | null {
  const length = value.trim().length;
  if (length < AI_INTRODUCTION_MIN_LENGTH) return `متن معرفی باید حداقل ${AI_INTRODUCTION_MIN_LENGTH} کاراکتر باشد.`;
  if (length > AI_INTRODUCTION_MAX_LENGTH) return `متن معرفی نباید بیشتر از ${AI_INTRODUCTION_MAX_LENGTH} کاراکتر باشد.`;
  return null;
}
export const formatPercentFa = (value: number) => `${Math.max(0,Math.min(100,value)).toLocaleString("fa-IR")}٪`;
export const formatDateTimeFa = (value: string) => new Intl.DateTimeFormat("fa-IR", {dateStyle:"medium",timeStyle:"short"}).format(new Date(value));
export function mapAiResponse(data: AIMatchingResponse, request: string) {
  const rooms: AIMatch[] = data.rooms.map(room => ({
    id: String(room.id), roomId: room.id, kind:"room", title:`اتاق ${room.roomNumber}`,
    subtitle:`${room.buildingName} · ${room.floor == null ? "طبقه ثبت نشده" : `طبقه ${room.floor}`}`,
    score:room.compatibilityPercent, traits:[`${room.availableBeds} تخت آزاد`,`${room.capacity} ظرفیت`,...room.amenities.map(a=>a.name).filter((v):v is string=>Boolean(v))].slice(0,5),
    description:room.reason, facts:[{label:"ساختمان",value:room.buildingName},{label:"طبقه",value:room.floor == null ? "ثبت نشده" : String(room.floor)},{label:"مساحت",value:room.area == null ? "ثبت نشده" : `${room.area} مترمربع`},{label:"ظرفیت",value:String(room.capacity)},{label:"تخت اشغال‌شده",value:String(room.occupiedBeds)},{label:"رزرو در انتظار",value:String(room.pendingBeds)},{label:"تخت آزاد",value:String(room.availableBeds)},{label:"امکانات",value:room.amenities.map(a=>a.name).filter(Boolean).join("، ") || room.facilities.join("، ") || "ثبت نشده"}]
  }));
  const students: AIMatch[] = data.students.map(student => ({
    id:`student-room-${student.roomId}-${student.matchLabel}`, roomId:student.roomId, kind:"student", title:student.matchLabel,
    subtitle:`${student.buildingName} · اتاق ${student.roomNumber}`, score:student.compatibilityPercent,
    traits:["پیشنهاد ناشناس","ساکن فعلی اتاق"], description:student.reason,
    facts:[{label:"ساختمان",value:student.buildingName},{label:"شماره اتاق",value:student.roomNumber},{label:"شناسه اتاق",value:String(student.roomId)}]
  }));
  return {request,generatedAt:data.meta.generatedAt,rooms,students,meta:data.meta};
}
