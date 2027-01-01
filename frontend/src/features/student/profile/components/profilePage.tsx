"use client";

import { useState } from "react";
import { UserRound, RefreshCw } from "lucide-react";
import { useProfile } from "../hooks/useProfile";
import { ProfileHero, PersonalInfoCard, LifestylePreferences, ProfileCompletionCard, ResidenceCard, EditProfileDialog } from "./index";

export default function ProfilePage() {
  const { profileData, loading, saving, error, refresh, updateProfile, updateAvatar } = useProfile();
  const [isEditOpen, setIsEditOpen] = useState(false);
  if (loading && !profileData) return <main className="grid min-h-64 place-items-center"><p className="text-sm text-muted-foreground">در حال دریافت اطلاعات پروفایل...</p></main>;

  if (!profileData) return <main className="space-y-4 rounded-2xl border border-border bg-card p-6">
    <p className="text-sm text-red-600">{error || "دریافت اطلاعات پروفایل ناموفق بود."}</p>
    <button type="button" onClick={() => void refresh()} className="inline-flex items-center gap-2 rounded-xl bg-primary px-4 py-2 text-sm text-white"><RefreshCw size={15} /> تلاش مجدد</button>
  </main>;

  const handleSave = async (updates: Parameters<typeof updateProfile>[0]) => {
    await updateProfile(updates);
    setIsEditOpen(false);
  };

  return (
    <main className="space-y-6 pb-8">
      <div className="flex items-center gap-3">
        <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary/10 text-primary"><UserRound size={22} /></div>
        <div><h1 className="text-xl font-extrabold text-foreground">پروفایل من</h1><p className="mt-1 text-xs text-muted-foreground">اطلاعات شخصی و ترجیحات زندگی خود را مدیریت کنید.</p></div>
      </div>
      {error && <p role="alert" className="rounded-xl border border-red-300 bg-red-50 p-3 text-xs text-red-700">{error}</p>}
      <ProfileHero profile={profileData.profile} onEdit={() => setIsEditOpen(true)} onAvatarChange={updateAvatar} />
      {saving && <p className="text-xs text-muted-foreground">در حال ذخیره تغییرات...</p>}
      <div className="grid grid-cols-1 items-start gap-5 xl:grid-cols-3">
        <div className="space-y-5 xl:col-span-2">
          <PersonalInfoCard profile={profileData.profile} onEdit={() => setIsEditOpen(true)} />
          <LifestylePreferences lifestyle={profileData.lifestyle} description={profileData.profile.description} />
        </div>
        <aside className="space-y-5">
          <ProfileCompletionCard completion={profileData.completion} onEdit={() => setIsEditOpen(true)} />
          <ResidenceCard residence={profileData.residence} />
        </aside>
      </div>
      {isEditOpen && <EditProfileDialog initialData={profileData} onClose={() => setIsEditOpen(false)} onSave={handleSave} saving={saving} />}
    </main>
  );
}
