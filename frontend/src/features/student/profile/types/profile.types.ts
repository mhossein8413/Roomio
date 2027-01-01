export type ProfileData = {
  name: string;
  studentId: string;
  email: string;
  phone: string;
  major: string;
  degree: string;
  gender: string;
  entryYear: string;
  avatar: string | null;
  description: string;
};

export type LifestylePreference = {
  key: "sleep" | "cleanliness" | "noise" | "study" | "social";
  title: string;
  options: string[];
  selected: string;
  icon: string;
};

export type LifestyleData = {
  preferences: LifestylePreference[];
  smoking: string;
  sensitivities: string[];
};

export type RoomAssignment = {
  building: string;
  floor: string;
  room: string;
  bed: string;
  status: "active" | "inactive";
};

export type ProfilePageData = {
  profile: ProfileData;
  lifestyle: LifestyleData;
  residence: RoomAssignment | null;
  completion: number;
};

export type ProfileUpdatePayload = {
  lifestyle: {
    sleepSchedule: string;
    cleanlinessSensitivity: number;
    noiseTolerance: number;
    studyHabits: string;
    socialLevel: number;
    smokingHabit: string;
    sensitivities: string[];
  };
  description: string;
};

export interface StudentProfileResponse {
  success: boolean;
  code?: string;
  message?: string;
  student?: { id: number };
  profile: {
    first_name: string;
    last_name: string;
    email: string;
    student_number: string | null;
    phone_number: string | null;
    major: string | null;
    degree: string | null;
    entry_year: number | null;
    gender: string | null;
    description: string | null;
    profile_image: string | null;
  };
  lifestyle: {
    sleep_schedule: string | null;
    cleanliness_sensitivity: number | null;
    noise_tolerance: number | null;
    study_habits: string | null;
    social_level: number | null;
    smoking_habit: string | null;
    sensitivities: string[] | null;
    is_completed: boolean;
    completed_at: string | null;
  };
  profile_completion?: {
    is_completed: boolean;
    missing_fields: string[];
  };
  residence:RoomAssignment |null
}

export interface StudentProfileSaveResponse {
  success: boolean;
  code?: string;
  message?: string;
  profile?: StudentProfileResponse["profile"];
  lifestyle?: StudentProfileResponse["lifestyle"];
  profile_completion?: StudentProfileResponse["profile_completion"];
}
