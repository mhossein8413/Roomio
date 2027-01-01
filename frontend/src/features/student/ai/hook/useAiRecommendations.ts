"use client";
import { useCallback, useEffect, useState } from "react";
import type { AIMatch, AIRecommendation } from "../types/ai.types";
import { aiApi, AiMatchingError } from "../api/aiApi";
import { mapAiResponse, validateIntroduction } from "../util/ai.utils";
export function useAiRecommendations(initialRequest = "") {
  const [request,setRequest]=useState(initialRequest); const [recommendation,setRecommendation]=useState<AIRecommendation|null>(null);
  const [selectedMatch,setSelectedMatch]=useState<AIMatch|null>(null); const [loading,setLoading]=useState(true); const [initializing,setInitializing]=useState(true);
  const [error,setError]=useState<string|null>(null); const [errorStatus,setErrorStatus]=useState<number|null>(null);
  useEffect(() => {
    let active = true;
    const loadSaved = async () => {
      try {
        const saved = await aiApi.getSavedRecommendations();
        if (active) {
          setRecommendation(mapAiResponse(saved, ""));
          setError(null);
          setErrorStatus(null);
        }
      } catch (e) {
        const err = e instanceof AiMatchingError ? e : null;
        // 404 means this student has not generated recommendations yet.
        if (active && err?.status !== 404) {
          setError(e instanceof Error ? e.message : "دریافت پیشنهادهای ذخیره‌شده ناموفق بود.");
          setErrorStatus(err?.status ?? null);
        }
      } finally {
        if (active) {
          setInitializing(false);
          setLoading(false);
        }
      }
    };
    void loadSaved();
    return () => { active = false; };
  }, []);

  const generate=useCallback(async(value=request)=>{
    const clean=value.trim(); const validation=validateIntroduction(clean);
    if(validation){setError(validation);setErrorStatus(400);return;}
    if(loading)return;
    setLoading(true);setError(null);setErrorStatus(null);
    try { const response=await aiApi.recommendations(clean); setRecommendation(mapAiResponse(response,clean)); setRequest(clean); setSelectedMatch(null); }
    catch(e){const err=e instanceof AiMatchingError?e:null;setError(e instanceof Error?e.message:"دریافت پیشنهادهای هوشمند ناموفق بود.");setErrorStatus(err?.status ?? null);}
    finally{setLoading(false);}
  },[request,loading]);
  const reset=useCallback(()=>{setRecommendation(null);setSelectedMatch(null);setError(null);setErrorStatus(null);},[]);
  return {request,setRequest,recommendation,selectedMatch,setSelectedMatch,loading,initializing,error,errorStatus,generate,reset};
}
