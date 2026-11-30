export type GameTitle = "lol" | "valorant";

export interface SeriesSummary {
  seriesId: string;
  title: GameTitle;
  tournament: string;
  patch: string;
  format: string;
  startedAt: string;
  teams: { id: string; name: string; tag: string }[];
  gameCount: number;
  eventCount: number;
  draftActionCount: number;
  scoreline: string;
  source: "preloaded" | "uploaded";
}

export interface TeamOption {
  id: string;
  name: string;
  tag: string;
  region: string;
  title: GameTitle;
  isCloud9: boolean;
  seriesCount: number;
  gameCount: number;
}

export interface GridSchemaDiagnostics {
  seriesId: string;
  schemaVersion: string;
  title: GameTitle;
  valid: boolean;
  gameCount: number;
  totalDraftActions: number;
  totalEvents: number;
  totalPlayerRows: number;
  teams: string[];
  warnings: string[];
}

export interface DraftSlot {
  unit: string;
  role: string;
}

export interface DraftCatalogUnit {
  name: string;
  roles: string[];
  meta: number;
  archetype: string;
  maps: Record<string, number>;
}

export interface DraftCatalog {
  title: GameTitle;
  roles: string[];
  maps: string[];
  units: DraftCatalogUnit[];
  preset: {
    name: string;
    mapName: string;
    opponentTeamId: string;
    blueBans: string[];
    redBans: string[];
    bluePicks: DraftSlot[];
    redPicks: DraftSlot[];
  };
}

export interface DraftEvaluationRequest {
  title: GameTitle;
  mapName?: string;
  blueTeamName: string;
  redTeamName: string;
  opponentTeamId?: string;
  blueSideFocus: boolean;
  blueBans: string[];
  redBans: string[];
  bluePicks: DraftSlot[];
  redPicks: DraftSlot[];
}

export interface WinProbFactor {
  factor: string;
  label: string;
  delta: number;
  explanation: string;
}

export interface SynergyLink {
  unitA: string;
  unitB: string;
  team: "blue" | "red";
  bonus: number;
  reason: string;
}

export interface CounterMatchup {
  ourUnit: string;
  enemyUnit: string;
  delta: number;
  reason: string;
}

export interface DraftRecommendation {
  unit: string;
  role: string;
  actionType: "pick" | "ban";
  projectedWinProb: number;
  winProbDelta: number;
  synergyScore: number;
  counterScore: number;
  comfortDenialScore: number;
  archetype: string;
  rationale: string;
}

export interface DraftEvaluationResponse {
  title: GameTitle;
  mapName: string;
  blueWinProb: number;
  redWinProb: number;
  deltaFromBaseline: number;
  confidence: number;
  blueArchetype: string;
  redArchetype: string;
  missingRolesBlue: string[];
  missingRolesRed: string[];
  deltaBreakdown: WinProbFactor[];
  synergies: SynergyLink[];
  counters: CounterMatchup[];
  recommendations: DraftRecommendation[];
  nextPhaseHint: string;
  computeTimeMs?: number;
}

export interface BanPriorityItem {
  unit: string;
  role: string;
  presencePct: number;
  opponentWinRate: number;
  priorityScore: number;
  tier: "Must-Ban" | "High Priority" | "Situational";
  rationale: string;
}

export interface EarlyGamePattern {
  metric: string;
  value: string;
  benchmark: string;
  signal: "threat" | "exploitable" | "neutral";
  detail: string;
}

export interface PlayerTendency {
  handle: string;
  role: string;
  gamesPlayed: number;
  signatureUnits: string[];
  winRate: number;
  primaryMetricLabel: string;
  primaryMetricValue: number;
  secondaryMetricLabel: string;
  secondaryMetricValue: number;
  scoutingNote: string;
}

export interface ScoutingReport {
  teamId: string;
  teamName: string;
  teamTag: string;
  title: GameTitle;
  seriesAnalyzed: string[];
  gamesAnalyzed: number;
  overallWinRate: number;
  threatRating: number;
  executiveSummary: string;
  banPriorities: BanPriorityItem[];
  earlyPatterns: EarlyGamePattern[];
  playerTendencies: PlayerTendency[];
  mapOrSideSplits: { label: string; games: number; wins: number; winRate: number }[];
  gamePlanCounters: string[];
  generatedAt: string;
  computeTimeMs?: number;
}

export interface CoachCitation {
  seriesId: string;
  gameNumber: number;
  mapName: string;
  timestamp: string;
  evidence: string;
}

export interface CoachAskResponse {
  answer: string;
  keyTakeaways: string[];
  recommendedActions: string[];
  citations: CoachCitation[];
  confidence: number;
  mode: string;
  computeTimeMs?: number;
}

export interface VodReviewCard {
  id: string;
  seriesId: string;
  gameNumber: number;
  mapName: string;
  timestampDisplay: string;
  gameTimeSec: number;
  roundNumber?: number | null;
  eventType: string;
  teamTag: string;
  actor: string;
  unit: string;
  location: string;
  winProbDelta: number;
  severity: "critical" | "turning-point" | "positive";
  headline: string;
  coachingTakeaway: string;
  drillFocus: string;
}

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail?.message) {
        const extra = Array.isArray(body.detail.details) && body.detail.details.length
          ? ` — ${body.detail.details.join("; ")}`
          : "";
        msg = `${body.detail.message}${extra}`;
      } else if (typeof body?.detail === "string") {
        msg = body.detail;
      }
    } catch {
      // keep default msg
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  listSeries: (title: GameTitle) =>
    fetchJson<{ series: SeriesSummary[]; teams: TeamOption[]; count: number }>(
      `/api/series?title=${title}`
    ),
  getSeriesDetail: (seriesId: string) =>
    fetchJson<{
      summary: SeriesSummary;
      diagnostics: GridSchemaDiagnostics;
      series: Record<string, unknown>;
    }>(`/api/series/${encodeURIComponent(seriesId)}`),
  uploadSeriesJson: (payload: unknown) =>
    fetchJson<{
      status: string;
      parseTimeMs: number;
      summary: SeriesSummary;
      diagnostics: GridSchemaDiagnostics;
    }>("/api/series/upload", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  getDraftCatalog: (title: GameTitle) =>
    fetchJson<DraftCatalog>(`/api/draft/catalog?title=${title}`),
  evaluateDraft: (req: DraftEvaluationRequest) =>
    fetchJson<DraftEvaluationResponse>("/api/draft/evaluate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(req),
    }),
  getScoutingReport: (teamId: string) =>
    fetchJson<ScoutingReport>(`/api/scouting/${encodeURIComponent(teamId)}`),
  askCoach: (body: {
    question: string;
    title: GameTitle;
    opponentTeamId?: string;
    seriesId?: string;
    draftContext?: DraftEvaluationRequest;
  }) =>
    fetchJson<CoachAskResponse>("/api/coach/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  getVodCards: (seriesId: string) =>
    fetchJson<{ seriesId: string; title: GameTitle; tournament: string; cards: VodReviewCard[]; count: number }>(
      `/api/vod/${encodeURIComponent(seriesId)}`
    ),
};
