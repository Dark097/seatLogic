export interface Citation {
  doc_id: string;
  title: string;
  year: number;
  page_num: number;
  section_heading: string;
  source_url: string;
  score: number;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  providerUsed?: string;
  degradedMode?: boolean;
  cacheHit?: boolean;
  intent?: string;
  timestamp: string;
}

export interface UserProfile {
  rank?: number;
  jee_main_rank?: number;
  jee_adv_rank?: number;
  rank_exam?: "JEE_MAIN" | "JEE_ADVANCED";
  seat_type: string;
  gender: string;
  quota_focus?: string;
  year_focus?: number;
}

export interface RankOption {
  institute: string;
  institute_type: string;
  academic_program: string;
  quota: string;
  seat_type: string;
  gender: string;
  years_available: number;
  best_closing_rank: number;
  worst_closing_rank: number;
  avg_closing_rank: number;
  min_year: number;
  max_year: number;
  chance: "Safe" | "Target" | "Ambitious";
}

export interface RankOptionsResponse {
  rank: number;
  seat_type: string;
  gender: string;
  years_analyzed: number[];
  total_matches: number;
  options: RankOption[];
}

export interface PreferenceItem {
  institute: string;
  academic_program: string;
  quota: string;
  seat_type?: string;
  gender?: string;
}

export interface SimulationRound {
  round: number;
  status: "ALLOTTED" | "UPGRADED" | "RETAINED" | "NO_SEAT";
  preference_no: number | null;
  allocation: PreferenceItem | null;
  closing_rank: number | null;
}

export interface SimulationResponse {
  year: number;
  rank: number;
  rounds: SimulationRound[];
  final_allocation: SimulationRound | null;
  note: string;
}

export interface MistakeItem {
  code: string;
  severity: "high" | "medium" | "info";
  preference_no: number | null;
  message: string;
}

export interface MistakeResponse {
  year: number;
  rank: number;
  total_choices: number;
  reachable_choices: number;
  mistake_count: number;
  mistakes: MistakeItem[];
}

export interface StatusResponse {
  mode: "live_llm" | "extractive_fallback";
  active_sessions: number;
  cache_entries: number;
  providers: Record<string, { configured: boolean; cooldown_s: number }>;
}

export interface HealthResponse {
  status: string;
  uptime_seconds: number;
  artifacts: {
    sqlite_exists: boolean;
    graph_exists: boolean;
    chroma_exists: boolean;
  };
}
