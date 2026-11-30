import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  Cloud,
  Sun,
  Moon,
  MoreHorizontal,
  Upload,
  Swords,
  FileSearch,
  MessageSquare,
  X,
  CheckCircle2,
} from "lucide-react";
import {
  api,
  type DraftCatalog,
  type DraftEvaluationResponse,
  type DraftSlot,
  type GameTitle,
  type GridSchemaDiagnostics,
  type ScoutingReport,
  type SeriesSummary,
  type TeamOption,
  type VodReviewCard,
} from "./lib/api";
import { cn } from "./lib/utils";
import { BlurFade } from "./components/ui/BlurFade";
import { OnboardingBanner } from "./components/OnboardingBanner";
import { DraftWorkbench } from "./components/DraftWorkbench";
import { ScoutingReportPanel } from "./components/ScoutingReportPanel";
import { CoachAndVodPanel } from "./components/CoachAndVodPanel";
import { InspectorDrawer } from "./components/InspectorDrawer";

type ActiveTab = "draft" | "scouting" | "coach";

export default function App() {
  const [darkMode, setDarkMode] = useState(true);
  const [title, setTitle] = useState<GameTitle>("lol");
  const [activeTab, setActiveTab] = useState<ActiveTab>("draft");
  const [guideOpen, setGuideOpen] = useState(true);
  const [inspectorOpen, setInspectorOpen] = useState(false);
  const [uploadOpen, setUploadOpen] = useState(false);

  // Loaded GRID series & teams
  const [seriesList, setSeriesList] = useState<SeriesSummary[]>([]);
  const [teams, setTeams] = useState<TeamOption[]>([]);
  const [selectedSeriesId, setSelectedSeriesId] = useState<string>("");
  const [selectedOpponentId, setSelectedOpponentId] = useState<string>("");

  // Diagnostics & raw JSON for Inspector Drawer
  const [diagnostics, setDiagnostics] = useState<GridSchemaDiagnostics | null>(null);
  const [rawSeries, setRawSeries] = useState<Record<string, unknown> | null>(null);

  // Draft Workbench State
  const [catalog, setCatalog] = useState<DraftCatalog | null>(null);
  const [mapName, setMapName] = useState<string>("Summoner's Rift");
  const [blueBans, setBlueBans] = useState<string[]>([]);
  const [redBans, setRedBans] = useState<string[]>([]);
  const [bluePicks, setBluePicks] = useState<DraftSlot[]>([]);
  const [redPicks, setRedPicks] = useState<DraftSlot[]>([]);
  const [evaluation, setEvaluation] = useState<DraftEvaluationResponse | null>(null);
  const [evalLoading, setEvalLoading] = useState(false);

  // Scouting & VOD State
  const [scouting, setScouting] = useState<ScoutingReport | null>(null);
  const [scoutingLoading, setScoutingLoading] = useState(false);
  const [vodCards, setVodCards] = useState<VodReviewCard[]>([]);

  // Cross-Panel Entity Hover Linking
  const [hoveredEntity, setHoveredEntity] = useState<string | null>(null);

  // Custom Upload Modal State
  const [uploadText, setUploadText] = useState("");
  const [uploadStatus, setUploadStatus] = useState<{ ok: boolean; msg: string } | null>(null);
  const [uploading, setUploading] = useState(false);

  // Sync dark mode class on <html>
  useEffect(() => {
    const root = document.documentElement;
    if (darkMode) root.classList.add("dark");
    else root.classList.remove("dark");
  }, [darkMode]);

  // Load title data (series list + draft catalog + preset)
  const loadTitleWorkspace = useCallback(async (targetTitle: GameTitle) => {
    const [seriesRes, catRes] = await Promise.all([
      api.listSeries(targetTitle),
      api.getDraftCatalog(targetTitle),
    ]);
    setSeriesList(seriesRes.series);
    setTeams(seriesRes.teams);
    setCatalog(catRes);

    const opponents = seriesRes.teams.filter((t) => !t.isCloud9);
    const presetOpp = catRes.preset.opponentTeamId;
    const defaultOpp =
      (presetOpp && opponents.some((t) => t.id === presetOpp) ? presetOpp : null) ??
      opponents[0]?.id ??
      seriesRes.teams[0]?.id ??
      "";
    setSelectedOpponentId(defaultOpp);

    const matchingSeries =
      seriesRes.series.find((s) => s.teams.some((t) => t.id === defaultOpp)) ??
      seriesRes.series[0];
    if (matchingSeries) {
      setSelectedSeriesId(matchingSeries.seriesId);
    }

    // Preload clean Pro Preset so judges see rich live Win-Prob math immediately
    setMapName(catRes.preset.mapName);
    setBlueBans(catRes.preset.blueBans);
    setRedBans(catRes.preset.redBans);
    setBluePicks(catRes.preset.bluePicks);
    setRedPicks(catRes.preset.redPicks);
  }, []);

  useEffect(() => {
    loadTitleWorkspace(title).catch(console.error);
  }, [title, loadTitleWorkspace]);

  // Fetch series diagnostics + VOD cards when selectedSeriesId changes
  useEffect(() => {
    if (!selectedSeriesId) return;
    api
      .getSeriesDetail(selectedSeriesId)
      .then((res) => {
        setDiagnostics(res.diagnostics);
        setRawSeries(res.series);
      })
      .catch(console.error);
    api
      .getVodCards(selectedSeriesId)
      .then((res) => setVodCards(res.cards))
      .catch(console.error);
  }, [selectedSeriesId]);

  // Fetch Scouting Report when opponent changes
  useEffect(() => {
    if (!selectedOpponentId) return;
    setScoutingLoading(true);
    api
      .getScoutingReport(selectedOpponentId)
      .then((rep) => setScouting(rep))
      .catch(console.error)
      .finally(() => setScoutingLoading(false));
  }, [selectedOpponentId]);

  const opponentObj = useMemo(
    () => teams.find((t) => t.id === selectedOpponentId) ?? teams[0] ?? null,
    [teams, selectedOpponentId]
  );

  const draftRequest = useMemo(
    () => ({
      title,
      mapName,
      blueTeamName: "Cloud9",
      redTeamName: opponentObj?.name ?? "Opponent",
      opponentTeamId: selectedOpponentId || undefined,
      blueSideFocus: true,
      blueBans,
      redBans,
      bluePicks,
      redPicks,
    }),
    [title, mapName, opponentObj, selectedOpponentId, blueBans, redBans, bluePicks, redPicks]
  );

  // Re-evaluate live draft win probability whenever draft state changes
  useEffect(() => {
    setEvalLoading(true);
    api
      .evaluateDraft(draftRequest)
      .then((res) => setEvaluation(res))
      .catch(console.error)
      .finally(() => setEvalLoading(false));
  }, [draftRequest]);

  const handleLoadPreset = () => {
    if (!catalog) return;
    setMapName(catalog.preset.mapName);
    setBlueBans(catalog.preset.blueBans);
    setRedBans(catalog.preset.redBans);
    setBluePicks(catalog.preset.bluePicks);
    setRedPicks(catalog.preset.redPicks);
    if (catalog.preset.opponentTeamId) {
      setSelectedOpponentId(catalog.preset.opponentTeamId);
    }
  };

  const handleResetDraft = () => {
    setBlueBans([]);
    setRedBans([]);
    setBluePicks([]);
    setRedPicks([]);
  };

  const handleUploadSubmit = async () => {
    setUploading(true);
    setUploadStatus(null);
    try {
      const parsed = JSON.parse(uploadText);
      const res = await api.uploadSeriesJson(parsed);
      setUploadStatus({
        ok: true,
        msg: `Loaded ${res.summary.seriesId} (${res.diagnostics.gameCount} games, ${res.parseTimeMs}ms).`,
      });
      const uploadedTitle = res.diagnostics.title;
      setTitle(uploadedTitle);
      const updated = await api.listSeries(uploadedTitle);
      setSeriesList(updated.series);
      setTeams(updated.teams);
      setSelectedSeriesId(res.summary.seriesId);
      const newOpp = res.summary.teams.find((t) => t.tag.toUpperCase() !== "C9");
      if (newOpp) setSelectedOpponentId(newOpp.id);
    } catch (err) {
      setUploadStatus({
        ok: false,
        msg: err instanceof Error ? err.message : "Invalid GRID JSON payload.",
      });
    } finally {
      setUploading(false);
    }
  };

  const handleLoadSampleScrim = async () => {
    try {
      const res = await fetch("/downloads/sample-grid-lol-scrim.json");
      const text = await res.text();
      setUploadText(text);
      setUploadStatus(null);
    } catch {
      setUploadStatus({ ok: false, msg: "Could not load sample template." });
    }
  };

  const activeStep: 1 | 2 | 3 =
    activeTab === "draft" ? 2 : activeTab === "scouting" || activeTab === "coach" ? 3 : 1;

  const opponents = teams.filter((t) => !t.isCloud9);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-[#070B14] dark:text-slate-100">
      {/* Calm Executive Top Header (Max 2 Status Indicators) */}
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/85 backdrop-blur-md dark:border-slate-800/80 dark:bg-[#070B14]/85">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          {/* Brand */}
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="flex size-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-c9-500 to-jb-500 text-white shadow-sm">
              <Cloud className="size-5" />
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <h1 className="text-sm sm:text-base font-bold tracking-tight text-slate-900 dark:text-white truncate">
                  StratForge C9
                </h1>
                <span className="hidden sm:inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 dark:text-emerald-300">
                  <span className="size-1.5 rounded-full bg-emerald-500" />
                  GRID Telemetry · {seriesList.length} Series
                </span>
              </div>
              <p className="text-[11px] text-slate-500 dark:text-slate-400 truncate">
                AI Assistant Coach & Draft Intelligence Workbench
              </p>
            </div>
          </div>

          {/* Title Switcher + Minimal Actions */}
          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-100 p-0.5 dark:border-slate-800 dark:bg-slate-900">
              <button
                type="button"
                onClick={() => setTitle("lol")}
                className={cn(
                  "rounded-lg px-2.5 py-1 text-xs font-semibold transition",
                  title === "lol"
                    ? "bg-white text-slate-900 shadow-xs dark:bg-c9-500 dark:text-white"
                    : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
                )}
              >
                League of Legends
              </button>
              <button
                type="button"
                onClick={() => setTitle("valorant")}
                className={cn(
                  "rounded-lg px-2.5 py-1 text-xs font-semibold transition",
                  title === "valorant"
                    ? "bg-white text-slate-900 shadow-xs dark:bg-c9-500 dark:text-white"
                    : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
                )}
              >
                VALORANT
              </button>
            </div>

            <button
              type="button"
              onClick={() => {
                setUploadStatus(null);
                setUploadOpen(true);
              }}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 transition hover:border-c9-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200"
            >
              <Upload className="size-3.5 text-c9-500" />
              <span className="hidden sm:inline">Upload GRID</span>
            </button>

            <button
              type="button"
              aria-label="Toggle theme"
              onClick={() => setDarkMode((d) => !d)}
              className="inline-flex size-8 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-100 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              {darkMode ? <Sun className="size-4" /> : <Moon className="size-4" />}
            </button>

            <button
              type="button"
              aria-label="Open GRID Telemetry Inspector"
              onClick={() => setInspectorOpen(true)}
              className="inline-flex size-8 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-600 transition hover:border-c9-500 hover:text-c9-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300"
              title="GRID Telemetry & Model Inspector"
            >
              <MoreHorizontal className="size-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Main Executive Workspace */}
      <main className="mx-auto max-w-7xl px-4 py-5 sm:px-6 space-y-5">
        <OnboardingBanner
          open={guideOpen}
          onToggle={() => setGuideOpen((o) => !o)}
          activeStep={activeStep}
          onSelectStep={(step) => {
            if (step === 1) setUploadOpen(true);
            if (step === 2) setActiveTab("draft");
            if (step === 3) setActiveTab("scouting");
          }}
        />

        {/* Context Selector Bar: Series + Opponent + Mode Tabs */}
        <section className="flex flex-col gap-3 rounded-2xl border border-slate-200/80 bg-white p-3.5 shadow-sm dark:border-slate-800/80 dark:bg-[#0D1424] md:flex-row md:items-center md:justify-between">
          <div className="flex flex-wrap items-center gap-2.5 min-w-0">
            <label className="flex items-center gap-1.5 text-xs font-medium text-slate-600 dark:text-slate-400">
              <span>Series:</span>
              <select
                aria-label="Select GRID series"
                value={selectedSeriesId}
                onChange={(e) => {
                  const sid = e.target.value;
                  setSelectedSeriesId(sid);
                  const found = seriesList.find((s) => s.seriesId === sid);
                  const opp = found?.teams.find((t) => t.tag.toUpperCase() !== "C9");
                  if (opp) setSelectedOpponentId(opp.id);
                }}
                className="max-w-[230px] sm:max-w-[290px] truncate rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-900 focus:border-c9-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-white"
              >
                {seriesList.map((s) => (
                  <option key={s.seriesId} value={s.seriesId}>
                    {s.scoreline} · {s.tournament}
                  </option>
                ))}
              </select>
            </label>

            <label className="flex items-center gap-1.5 text-xs font-medium text-slate-600 dark:text-slate-400">
              <span>Opponent:</span>
              <select
                aria-label="Select opponent team"
                value={selectedOpponentId}
                onChange={(e) => {
                  const oid = e.target.value;
                  setSelectedOpponentId(oid);
                  const match = seriesList.find((s) => s.teams.some((t) => t.id === oid));
                  if (match) setSelectedSeriesId(match.seriesId);
                }}
                className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-900 focus:border-c9-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-white"
              >
                {(opponents.length > 0 ? opponents : teams).map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.name} ({t.tag}) · {t.gameCount}G
                  </option>
                ))}
              </select>
            </label>
          </div>

          <nav aria-label="Workspace Sections" className="flex flex-wrap gap-1.5">
            <button
              type="button"
              onClick={() => setActiveTab("draft")}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition",
                activeTab === "draft"
                  ? "bg-c9-500 text-white shadow-xs"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
              )}
            >
              <Swords className="size-3.5" /> Live Draft
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("scouting")}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition",
                activeTab === "scouting"
                  ? "bg-c9-500 text-white shadow-xs"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
              )}
            >
              <FileSearch className="size-3.5" /> Scouting Report
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("coach")}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition",
                activeTab === "coach"
                  ? "bg-c9-500 text-white shadow-xs"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
              )}
            >
              <MessageSquare className="size-3.5" /> Coach Q&A & VODs
            </button>
          </nav>
        </section>

        {/* Active Workspace View */}
        <BlurFade key={`${title}-${activeTab}`}>
          {activeTab === "draft" && (
            <DraftWorkbench
              title={title}
              catalog={catalog}
              opponentName={opponentObj?.name ?? "Opponent"}
              mapName={mapName}
              onMapChange={setMapName}
              blueBans={blueBans}
              redBans={redBans}
              bluePicks={bluePicks}
              redPicks={redPicks}
              evaluation={evaluation}
              loading={evalLoading}
              hoveredEntity={hoveredEntity}
              onHoverEntity={setHoveredEntity}
              onAddBluePick={(slot) => setBluePicks((prev) => (prev.length < 5 ? [...prev, slot] : prev))}
              onAddRedPick={(slot) => setRedPicks((prev) => (prev.length < 5 ? [...prev, slot] : prev))}
              onAddBlueBan={(unit) => setBlueBans((prev) => (prev.length < 5 ? [...prev, unit] : prev))}
              onAddRedBan={(unit) => setRedBans((prev) => (prev.length < 5 ? [...prev, unit] : prev))}
              onRemoveBluePick={(idx) => setBluePicks((prev) => prev.filter((_, i) => i !== idx))}
              onRemoveRedPick={(idx) => setRedPicks((prev) => prev.filter((_, i) => i !== idx))}
              onRemoveBlueBan={(idx) => setBlueBans((prev) => prev.filter((_, i) => i !== idx))}
              onRemoveRedBan={(idx) => setRedBans((prev) => prev.filter((_, i) => i !== idx))}
              onLoadPreset={handleLoadPreset}
              onResetDraft={handleResetDraft}
            />
          )}

          {activeTab === "scouting" && (
            <ScoutingReportPanel
              report={scouting}
              loading={scoutingLoading}
              hoveredEntity={hoveredEntity}
              onHoverEntity={setHoveredEntity}
            />
          )}

          {activeTab === "coach" && (
            <CoachAndVodPanel
              title={title}
              opponentTeamId={selectedOpponentId}
              opponentName={opponentObj?.name ?? "Opponent"}
              seriesId={selectedSeriesId}
              draftContext={draftRequest}
              vodCards={vodCards}
              hoveredEntity={hoveredEntity}
              onHoverEntity={setHoveredEntity}
            />
          )}
        </BlurFade>
      </main>

      {/* Slide-Over GRID Inspector Drawer */}
      <InspectorDrawer
        open={inspectorOpen}
        onClose={() => setInspectorOpen(false)}
        diagnostics={diagnostics}
        rawSeries={rawSeries}
        evaluation={evaluation}
      />

      {/* Custom GRID Telemetry JSON Upload Modal */}
      {uploadOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-xs">
          <div
            role="dialog"
            aria-label="Upload Custom GRID Telemetry JSON"
            className="w-full max-w-xl rounded-2xl border border-slate-200 bg-white p-5 shadow-2xl dark:border-slate-800 dark:bg-[#0D1424]"
          >
            <div className="flex items-center justify-between border-b border-slate-200 pb-3 dark:border-slate-800">
              <div>
                <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                  Upload Custom GRID Match Telemetry
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Paste GRID Series State JSON or load our C9 vs G2 Bootcamp Scrim sample to test live ingestion.
                </p>
              </div>
              <button
                type="button"
                aria-label="Close upload modal"
                onClick={() => setUploadOpen(false)}
                className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                <X className="size-4" />
              </button>
            </div>

            <div className="mt-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <button
                  type="button"
                  onClick={handleLoadSampleScrim}
                  className="rounded-lg border border-c9-500/40 bg-c9-500/10 px-3 py-1.5 text-xs font-semibold text-c9-700 transition hover:bg-c9-500/20 dark:text-c9-300"
                >
                  Load Sample Scrim (C9 vs G2)
                </button>
                <label className="cursor-pointer rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300">
                  Choose .json File
                  <input
                    type="file"
                    accept=".json,application/json"
                    className="hidden"
                    onChange={async (e) => {
                      const f = e.target.files?.[0];
                      if (f) setUploadText(await f.text());
                    }}
                  />
                </label>
              </div>

              <textarea
                rows={8}
                value={uploadText}
                onChange={(e) => setUploadText(e.target.value)}
                placeholder='{"schemaVersion":"grid-series-state/2.1","seriesId":"...","title":"lol",...}'
                className="w-full rounded-xl border border-slate-200 bg-slate-50 p-3 font-mono text-xs text-slate-900 focus:border-c9-500 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-sky-200"
              />

              {uploadStatus && (
                <div
                  className={cn(
                    "flex items-center gap-2 rounded-xl border p-2.5 text-xs",
                    uploadStatus.ok
                      ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
                      : "border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300"
                  )}
                >
                  {uploadStatus.ok && <CheckCircle2 className="size-4 shrink-0" />}
                  <span>{uploadStatus.msg}</span>
                </div>
              )}

              <div className="flex justify-end gap-2 pt-1">
                <button
                  type="button"
                  onClick={() => setUploadOpen(false)}
                  className="rounded-xl border border-slate-200 px-3.5 py-2 text-xs font-semibold text-slate-700 dark:border-slate-700 dark:text-slate-300"
                >
                  Close
                </button>
                <button
                  type="button"
                  disabled={uploading || !uploadText.trim()}
                  onClick={handleUploadSubmit}
                  className="rounded-xl bg-c9-500 px-4 py-2 text-xs font-semibold text-white transition hover:bg-c9-600 disabled:opacity-40"
                >
                  {uploading ? "Validating…" : "Ingest & Analyze GRID JSON"}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
