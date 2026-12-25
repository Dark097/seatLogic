import type {
  Citation,
  HealthResponse,
  MistakeResponse,
  PreferenceItem,
  RankOptionsResponse,
  SimulationResponse,
  StatusResponse,
  UserProfile,
} from "../types";

const BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) msg = String(body.detail);
    } catch {
      /* ignore parse error */
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export function getHealth(): Promise<HealthResponse> {
  return request<HealthResponse>("/api/health");
}

export function getStatus(): Promise<StatusResponse> {
  return request<StatusResponse>("/api/status");
}

export function sendChat(
  session_id: string,
  message: string,
  user_profile: UserProfile
): Promise<{
  session_id: string;
  intent: string;
  answer: string;
  citations: Citation[];
  provider_used: string;
  model_used: string;
  degraded_mode: boolean;
  cache_hit: boolean;
  user_profile: UserProfile;
}> {
  return request("/api/chat", {
    method: "POST",
    body: JSON.stringify({ session_id, message, user_profile }),
  });
}

export function fetchRankOptions(params: {
  rank: number;
  seat_type: string;
  gender: string;
  quotas?: string[];
  lookback_years: number;
  institute_type?: string;
  rank_exam?: "JEE_MAIN" | "JEE_ADVANCED";
  include_arch_plan?: boolean;
  limit?: number;
}): Promise<RankOptionsResponse> {
  return request<RankOptionsResponse>("/api/ranks/options", {
    method: "POST",
    body: JSON.stringify(params),
  });
}

export function fetchInstitutes(
  year?: number
): Promise<{ institutes: { institute: string; institute_type: string }[] }> {
  const qs = year ? `?year=${year}` : "";
  return request(`/api/ranks/institutes${qs}`);
}

export function fetchPrograms(
  institute: string,
  year?: number
): Promise<{ institute: string; programs: string[]; quotas: string[] }> {
  const params = new URLSearchParams({ institute });
  if (year) params.set("year", String(year));
  return request(`/api/ranks/programs?${params.toString()}`);
}

export function runSimulation(params: {
  rank: number;
  preferences: PreferenceItem[];
  year: number;
  seat_type: string;
  gender: string;
}): Promise<SimulationResponse> {
  return request<SimulationResponse>("/api/simulate", {
    method: "POST",
    body: JSON.stringify(params),
  });
}

export function checkChoices(params: {
  rank: number;
  preferences: PreferenceItem[];
  year: number;
  seat_type: string;
  gender: string;
}): Promise<MistakeResponse> {
  return request<MistakeResponse>("/api/check-choices", {
    method: "POST",
    body: JSON.stringify(params),
  });
}
