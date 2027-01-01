"use client";

import { useEffect } from "react";
import { useAuthStore } from "@/src/features/auth/contexts/authContext";

export function Providers({ children }: { children: React.ReactNode }) {
  const initialize = useAuthStore((state) => state.initialize);

  useEffect(() => {
    initialize();
  }, [initialize]);

  return <>{children}</>;
}