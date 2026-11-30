import React, { useMemo, useState } from "react";
import {
  RotateCcw,
  Sparkles,
  Plus,
  X,
  ShieldAlert,
  TrendingUp,
  Zap,
  CheckCircle2,
} from "lucide-react";
import type {
  DraftCatalog,
  DraftEvaluationResponse,
  DraftRecommendation,
  DraftSlot,
  GameTitle,
} from "../lib/api";
import { cn } from "../lib/utils";
import { MagicCard } from "./ui/MagicCard";
import { BorderBeam } from "./ui/BorderBeam";
import { AnimatedCircularProgressBar } from "./ui/AnimatedCircularProgressBar";
import { NumberTicker } from "./ui/NumberTicker";

interface DraftWorkbenchProps {
  title: GameTitle;
  catalog: DraftCatalog | null;
  opponentName: string;
  mapName: string;
  onMapChange: (m: string) => void;
  blueBans: string[];
  redBans: string[];
  bluePicks: DraftSlot[];
  redPicks: DraftSlot[];
  evaluation: DraftEvaluationResponse | null;
  loading: boolean;
  hoveredEntity: string | null;
  onHoverEntity: (entity: string | null) => void;
  onAddBluePick: (slot: DraftSlot) => void;
  onAddRedPick: (slot: DraftSlot) => void;
  onAddBlueBan: (unit: string) => void;
  onAddRedBan: (unit: string) => void;
  onRemoveBluePick: (index: number) => void;
  onRemoveRedPick: (index: number) => void;
  onRemoveBlueBan: (index: number) => void;
  onRemoveRedBan: (index: number) => void;
  onLoadPreset: () => void;
  onResetDraft: () => void;
}

export function DraftWorkbench({
  title,
  catalog,
  opponentName,
  mapName,
  onMapChange,
  blueBans,
  redBans,
  bluePicks,
  redPicks,
  evaluation,
  loading,
  hoveredEntity,
  onHoverEntity,
  onAddBluePick,
  onAddRedPick,
  onAddBlueBan,
  onAddRedBan,
  onRemoveBluePick,
  onRemoveRedPick,
  onRemoveBlueBan,
  onRemoveRedBan,
  onLoadPreset,
  onResetDraft,
}: DraftWorkbenchProps) {
  const [selectedUnit, setSelectedUnit] = useState<string>("");
  const [roleFilter, setRoleFilter] = useState<string>("All");
  const [searchTerm, setSearchTerm] = useState<string>("");

  const unavailableLoL = useMemo(
    () =>
      new Set([
        ...blueBans,
        ...redBans,
        ...bluePicks.map((p) => p.unit),
        ...redPicks.map((p) => p.unit),
      ]),
    [blueBans, redBans, bluePicks, redPicks]
  );

  const filteredUnits = useMemo(() => {
    if (!catalog) return [];
    return catalog.units.filter((u) => {
      if (roleFilter !== "All" && !u.roles.includes(roleFilter)) return false;
      if (searchTerm.trim() && !u.name.toLowerCase().includes(searchTerm.trim().toLowerCase())) {
        return false;
      }
      return true;
    });
  }, [catalog, roleFilter, searchTerm]);

  const activeUnitObj = useMemo(() => {
    if (!catalog) return null;
    return catalog.units.find((u) => u.name === selectedUnit) || filteredUnits[0] || null;
  }, [catalog, selectedUnit, filteredUnits]);

  const isHighlighted = (name: string) =>
    Boolean(hoveredEntity && hoveredEntity.toLowerCase() === name.toLowerCase());

  const handleApplyRecommendation = (rec: DraftRecommendation) => {
    if (rec.actionType === "ban") {
      onAddBlueBan(rec.unit);
    } else if (bluePicks.length < 5) {
      onAddBluePick({ unit: rec.unit, role: rec.role });
    }
  };

  const prob = evaluation?.blueWinProb ?? 50.0;
  const delta = evaluation?.deltaFromBaseline ?? 0.0;
  const gaugeColor = prob >= 53 ? "#00AEEF" : prob <= 47 ? "#F43F5E" : "#8B5CF6";

  return (
    <div className="space-y-4 min-w-0">
      {/* Top Executive Win-Probability Summary Card */}
      <MagicCard className="relative shadow-sm">
        <BorderBeam size={110} duration={9} colorFrom="#00AEEF" colorTo="#6B57FF" />
        <div className="p-4 sm:p-5">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200/70 pb-3.5 dark:border-slate-800/80">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                  Live Draft & Win-Probability Simulator
                </h2>
                <span className="rounded-full bg-c9-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-c9-600 dark:text-c9-400">
                  {evaluation?.nextPhaseHint ?? "Ready"}
                </span>
              </div>
              <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                Real-time logistic win-rate engine powered by synergy, counter-pick, and GRID opponent comfort telemetry.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {title === "valorant" && catalog && (
                <select
                  aria-label="Select VALORANT map"
                  value={mapName}
                  onChange={(e) => onMapChange(e.target.value)}
                  className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-800 focus:border-c9-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                >
                  {catalog.maps.map((m) => (
                    <option key={m} value={m}>
                      Map: {m}
                    </option>
                  ))}
                </select>
              )}
              <button
                type="button"
                onClick={onLoadPreset}
                className="inline-flex items-center gap-1.5 rounded-lg bg-c9-500 px-3 py-1.5 text-xs font-semibold text-white shadow-sm transition hover:bg-c9-600"
              >
                <Sparkles className="size-3.5" /> Pro Preset
              </button>
              <button
                type="button"
                onClick={onResetDraft}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                <RotateCcw className="size-3.5" /> Reset
              </button>
            </div>
          </div>

          <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-12 items-center">
            {/* Circular Gauge */}
            <div className="flex items-center justify-center gap-4 md:col-span-4">
              <AnimatedCircularProgressBar
                value={prob}
                gaugePrimaryColor={gaugeColor}
                gaugeSecondaryColor="rgba(148, 163, 184, 0.22)"
                label="Cloud9 Win"
                className="size-32 shrink-0"
              />
              <div className="min-w-0 space-y-1.5">
                <div className="text-xs font-medium text-slate-500 dark:text-slate-400">
                  Win-% Delta
                </div>
                <div
                  className={cn(
                    "text-xl font-bold tabular-nums",
                    delta > 0
                      ? "text-emerald-600 dark:text-emerald-400"
                      : delta < 0
                      ? "text-rose-600 dark:text-rose-400"
                      : "text-slate-700 dark:text-slate-200"
                  )}
                >
                  <NumberTicker
                    value={delta}
                    decimalPlaces={1}
                    prefix={delta >= 0 ? "+" : ""}
                    suffix="%"
                  />
                </div>
                <div className="text-[11px] text-slate-500 dark:text-slate-400">
                  {evaluation?.blueArchetype ?? "Unassigned"} vs {evaluation?.redArchetype ?? "Unassigned"}
                </div>
                <div className="text-[11px] font-mono text-slate-500 dark:text-slate-400">
                  Confidence {evaluation?.confidence?.toFixed(0) ?? 58}%
                  {loading ? " · updating…" : ""}
                </div>
              </div>
            </div>

            {/* Factor Breakdown Bars */}
            <div className="md:col-span-8 space-y-2 min-w-0">
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                Transparent Win-Probability Factors
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {(evaluation?.deltaBreakdown ?? []).map((f) => (
                  <div
                    key={f.factor}
                    className="rounded-xl border border-slate-200/70 bg-slate-50/70 px-3 py-2 dark:border-slate-800 dark:bg-slate-950/50"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-medium text-slate-700 dark:text-slate-200 truncate">
                        {f.label}
                      </span>
                      <span
                        className={cn(
                          "font-mono text-xs font-semibold tabular-nums shrink-0",
                          f.delta > 0
                            ? "text-emerald-600 dark:text-emerald-400"
                            : f.delta < 0
                            ? "text-rose-600 dark:text-rose-400"
                            : "text-slate-500"
                        )}
                      >
                        {f.delta >= 0 ? `+${f.delta.toFixed(1)}` : f.delta.toFixed(1)}
                      </span>
                    </div>
                    <p className="mt-0.5 text-[11px] text-slate-500 dark:text-slate-400 line-clamp-1">
                      {f.explanation}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </MagicCard>

      {/* Live Draft Board: Cloud9 vs Opponent */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Cloud9 Side */}
        <MagicCard className="shadow-sm">
          <div className="p-4">
            <div className="flex items-center justify-between gap-2 mb-3">
              <div className="flex items-center gap-2">
                <span className="size-2.5 rounded-full bg-c9-500" />
                <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                  Cloud9 {title === "lol" ? "(Blue Side)" : "(C9 Comp)"}
                </h3>
              </div>
              <span className="font-mono text-xs text-c9-600 dark:text-c9-400">
                {bluePicks.length}/5 Picks
              </span>
            </div>

            {/* Bans */}
            <div className="mb-3">
              <div className="text-[11px] font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1.5">
                {title === "lol" ? "Cloud9 Bans" : "Map Bans"}
              </div>
              <div className="flex flex-wrap gap-1.5 min-h-[28px]">
                {blueBans.length === 0 ? (
                  <span className="text-xs text-slate-400 italic">No bans locked</span>
                ) : (
                  blueBans.map((ban, i) => (
                    <span
                      key={`${ban}-${i}`}
                      onMouseEnter={() => onHoverEntity(ban)}
                      onMouseLeave={() => onHoverEntity(null)}
                      className={cn(
                        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium transition cursor-default",
                        isHighlighted(ban)
                          ? "border-c9-500 bg-c9-500/20 text-c9-700 dark:text-c9-200 ring-2 ring-c9-500/40"
                          : "border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300"
                      )}
                    >
                      {ban}
                      <button
                        type="button"
                        aria-label={`Remove C9 ban ${ban}`}
                        onClick={() => onRemoveBlueBan(i)}
                        className="hover:text-rose-900 dark:hover:text-white"
                      >
                        <X className="size-3" />
                      </button>
                    </span>
                  ))
                )}
              </div>
            </div>

            {/* Picks */}
            <div className="space-y-1.5">
              {Array.from({ length: 5 }).map((_, idx) => {
                const slot = bluePicks[idx];
                if (!slot) {
                  return (
                    <div
                      key={idx}
                      className="flex items-center justify-between rounded-xl border border-dashed border-slate-300/80 px-3 py-2 text-xs text-slate-400 dark:border-slate-700/80"
                    >
                      <span>Pick Slot #{idx + 1}</span>
                      <span>Open</span>
                    </div>
                  );
                }
                const active = isHighlighted(slot.unit);
                return (
                  <div
                    key={`${slot.unit}-${idx}`}
                    onMouseEnter={() => onHoverEntity(slot.unit)}
                    onMouseLeave={() => onHoverEntity(null)}
                    className={cn(
                      "flex items-center justify-between gap-2 rounded-xl border px-3 py-2 transition",
                      active
                        ? "border-c9-500 bg-c9-500/15 ring-2 ring-c9-500/40"
                        : "border-c9-500/30 bg-c9-500/5 dark:border-c9-500/25 dark:bg-c9-500/10"
                    )}
                  >
                    <div className="flex items-center gap-2 min-w-0">
                      <span className="rounded-md bg-c9-500/20 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-c9-700 dark:text-c9-300 shrink-0">
                        {slot.role || "Flex"}
                      </span>
                      <span className="text-sm font-semibold text-slate-900 dark:text-white truncate">
                        {slot.unit}
                      </span>
                    </div>
                    <button
                      type="button"
                      aria-label={`Remove C9 pick ${slot.unit}`}
                      onClick={() => onRemoveBluePick(idx)}
                      className="rounded-md p-1 text-slate-400 hover:bg-slate-200/60 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200"
                    >
                      <X className="size-3.5" />
                    </button>
                  </div>
                );
              })}
            </div>
          </div>
        </MagicCard>

        {/* Opponent Side */}
        <MagicCard className="shadow-sm">
          <div className="p-4">
            <div className="flex items-center justify-between gap-2 mb-3">
              <div className="flex items-center gap-2 min-w-0">
                <span className="size-2.5 rounded-full bg-rose-500 shrink-0" />
                <h3 className="text-sm font-semibold text-slate-900 dark:text-white truncate">
                  {opponentName} {title === "lol" ? "(Red Side)" : "(Enemy Comp)"}
                </h3>
              </div>
              <span className="font-mono text-xs text-rose-600 dark:text-rose-400 shrink-0">
                {redPicks.length}/5 Picks
              </span>
            </div>

            {/* Opponent Bans */}
            <div className="mb-3">
              <div className="text-[11px] font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1.5">
                {title === "lol" ? `${opponentName} Bans` : "Opponent Map Bans"}
              </div>
              <div className="flex flex-wrap gap-1.5 min-h-[28px]">
                {redBans.length === 0 ? (
                  <span className="text-xs text-slate-400 italic">No bans locked</span>
                ) : (
                  redBans.map((ban, i) => (
                    <span
                      key={`${ban}-${i}`}
                      onMouseEnter={() => onHoverEntity(ban)}
                      onMouseLeave={() => onHoverEntity(null)}
                      className={cn(
                        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium transition cursor-default",
                        isHighlighted(ban)
                          ? "border-c9-500 bg-c9-500/20 text-c9-700 dark:text-c9-200 ring-2 ring-c9-500/40"
                          : "border-slate-300 bg-slate-100 text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
                      )}
                    >
                      {ban}
                      <button
                        type="button"
                        aria-label={`Remove opponent ban ${ban}`}
                        onClick={() => onRemoveRedBan(i)}
                        className="hover:text-rose-600"
                      >
                        <X className="size-3" />
                      </button>
                    </span>
                  ))
                )}
              </div>
            </div>

            {/* Opponent Picks */}
            <div className="space-y-1.5">
              {Array.from({ length: 5 }).map((_, idx) => {
                const slot = redPicks[idx];
                if (!slot) {
                  return (
                    <div
                      key={idx}
                      className="flex items-center justify-between rounded-xl border border-dashed border-slate-300/80 px-3 py-2 text-xs text-slate-400 dark:border-slate-700/80"
                    >
                      <span>Opponent Slot #{idx + 1}</span>
                      <span>Open</span>
                    </div>
                  );
                }
                const active = isHighlighted(slot.unit);
                return (
                  <div
                    key={`${slot.unit}-${idx}`}
                    onMouseEnter={() => onHoverEntity(slot.unit)}
                    onMouseLeave={() => onHoverEntity(null)}
                    className={cn(
                      "flex items-center justify-between gap-2 rounded-xl border px-3 py-2 transition",
                      active
                        ? "border-c9-500 bg-c9-500/15 ring-2 ring-c9-500/40"
                        : "border-rose-500/25 bg-rose-500/5 dark:border-rose-500/25 dark:bg-rose-500/10"
                    )}
                  >
                    <div className="flex items-center gap-2 min-w-0">
                      <span className="rounded-md bg-rose-500/20 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-rose-700 dark:text-rose-300 shrink-0">
                        {slot.role || "Flex"}
                      </span>
                      <span className="text-sm font-semibold text-slate-900 dark:text-white truncate">
                        {slot.unit}
                      </span>
                    </div>
                    <button
                      type="button"
                      aria-label={`Remove opponent pick ${slot.unit}`}
                      onClick={() => onRemoveRedPick(idx)}
                      className="rounded-md p-1 text-slate-400 hover:bg-slate-200/60 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200"
                    >
                      <X className="size-3.5" />
                    </button>
                  </div>
                );
              })}
            </div>
          </div>
        </MagicCard>
      </div>

      {/* Fast Unit Picker Bar */}
      <div className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm dark:border-slate-800/80 dark:bg-[#0D1424]">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
            Manual Draft Action — Add {title === "lol" ? "Champion" : "Agent"}
          </span>
          <div className="flex flex-wrap gap-1">
            {["All", ...(catalog?.roles ?? [])].map((role) => (
              <button
                key={role}
                type="button"
                onClick={() => setRoleFilter(role)}
                className={cn(
                  "rounded-lg px-2 py-1 text-[11px] font-medium transition",
                  roleFilter === role
                    ? "bg-c9-500 text-white"
                    : "bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
                )}
              >
                {role}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-12 gap-2.5 items-center">
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder={`Filter ${title === "lol" ? "champions" : "agents"}…`}
            className="sm:col-span-3 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-900 focus:border-c9-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-white"
          />
          <select
            aria-label="Choose unit"
            value={activeUnitObj?.name ?? ""}
            onChange={(e) => setSelectedUnit(e.target.value)}
            className="sm:col-span-4 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-900 focus:border-c9-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-white"
          >
            {filteredUnits.map((u) => {
              const disabled = title === "lol" && unavailableLoL.has(u.name);
              return (
                <option key={u.name} value={u.name} disabled={disabled}>
                  {u.name} ({u.roles.join("/")}) {disabled ? "— Taken" : ""}
                </option>
              );
            })}
          </select>

          <div className="sm:col-span-5 flex flex-wrap gap-1.5">
            <button
              type="button"
              disabled={!activeUnitObj || bluePicks.length >= 5 || (title === "lol" && unavailableLoL.has(activeUnitObj.name))}
              onClick={() =>
                activeUnitObj && onAddBluePick({ unit: activeUnitObj.name, role: activeUnitObj.roles[0] })
              }
              className="flex-1 inline-flex items-center justify-center gap-1 rounded-lg bg-c9-500 px-2.5 py-2 text-xs font-semibold text-white transition hover:bg-c9-600 disabled:opacity-40"
            >
              <Plus className="size-3.5" /> C9 Pick
            </button>
            <button
              type="button"
              disabled={!activeUnitObj || redPicks.length >= 5 || (title === "lol" && unavailableLoL.has(activeUnitObj.name))}
              onClick={() =>
                activeUnitObj && onAddRedPick({ unit: activeUnitObj.name, role: activeUnitObj.roles[0] })
              }
              className="flex-1 inline-flex items-center justify-center gap-1 rounded-lg bg-rose-600 px-2.5 py-2 text-xs font-semibold text-white transition hover:bg-rose-700 disabled:opacity-40"
            >
              <Plus className="size-3.5" /> Opp Pick
            </button>
            <button
              type="button"
              disabled={!activeUnitObj || blueBans.length >= 5}
              onClick={() => activeUnitObj && onAddBlueBan(activeUnitObj.name)}
              className="inline-flex items-center justify-center gap-1 rounded-lg border border-slate-300 bg-slate-100 px-2.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-200 disabled:opacity-40 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
            >
              <ShieldAlert className="size-3.5" /> Ban
            </button>
          </div>
        </div>
      </div>

      {/* Counter-Pick Recommendations + Synergy/Counter Matrix */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Ranked Recommendations */}
        <div className="lg:col-span-7 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm dark:border-slate-800/80 dark:bg-[#0D1424] min-w-0">
          <div className="flex items-center justify-between gap-2 mb-3">
            <div className="flex items-center gap-2">
              <TrendingUp className="size-4 text-c9-500" />
              <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                AI Counter-Pick & Target-Ban Engine
              </h3>
            </div>
            <span className="text-[11px] text-slate-500 dark:text-slate-400">
              Click any card to lock into draft
            </span>
          </div>

          <div className="space-y-2">
            {(evaluation?.recommendations ?? []).slice(0, 5).map((rec) => {
              const active = isHighlighted(rec.unit);
              return (
                <button
                  key={`${rec.actionType}-${rec.unit}`}
                  type="button"
                  onMouseEnter={() => onHoverEntity(rec.unit)}
                  onMouseLeave={() => onHoverEntity(null)}
                  onClick={() => handleApplyRecommendation(rec)}
                  className={cn(
                    "w-full flex flex-col sm:flex-row sm:items-center justify-between gap-2 rounded-xl border p-3 text-left transition",
                    active
                      ? "border-c9-500 bg-c9-500/15 ring-2 ring-c9-500/40"
                      : "border-slate-200/80 bg-slate-50/70 hover:border-c9-500/60 dark:border-slate-800 dark:bg-slate-950/50 dark:hover:border-c9-500/50"
                  )}
                >
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span
                        className={cn(
                          "rounded-md px-1.5 py-0.5 text-[10px] font-bold uppercase",
                          rec.actionType === "ban"
                            ? "bg-rose-500/20 text-rose-700 dark:text-rose-300"
                            : "bg-c9-500/20 text-c9-700 dark:text-c9-300"
                        )}
                      >
                        {rec.actionType}
                      </span>
                      <span className="text-sm font-semibold text-slate-900 dark:text-white">
                        {rec.unit}
                      </span>
                      <span className="text-xs text-slate-500 dark:text-slate-400">
                        · {rec.role} · {rec.archetype}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-600 dark:text-slate-400 break-words">
                      {rec.rationale}
                    </p>
                  </div>

                  <div className="flex sm:flex-col items-center sm:items-end justify-between gap-1 shrink-0">
                    <span
                      className={cn(
                        "font-mono text-sm font-bold tabular-nums",
                        rec.winProbDelta >= 0
                          ? "text-emerald-600 dark:text-emerald-400"
                          : "text-rose-600 dark:text-rose-400"
                      )}
                    >
                      {rec.winProbDelta >= 0 ? `+${rec.winProbDelta.toFixed(1)}%` : `${rec.winProbDelta.toFixed(1)}%`}
                    </span>
                    <span className="font-mono text-[11px] text-slate-500 dark:text-slate-400">
                      → {rec.projectedWinProb.toFixed(1)}% WR
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Active Synergies & Counter Matchups */}
        <div className="lg:col-span-5 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm dark:border-slate-800/80 dark:bg-[#0D1424] min-w-0 space-y-4">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <Zap className="size-4 text-jb-500" />
              <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                Active Synergy Combos
              </h3>
            </div>
            {(evaluation?.synergies ?? []).length === 0 ? (
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Lock 2+ synergistic picks to surface combo ratings.
              </p>
            ) : (
              <div className="space-y-2">
                {evaluation!.synergies.map((s, i) => {
                  const active = isHighlighted(s.unitA) || isHighlighted(s.unitB);
                  return (
                    <div
                      key={`${s.unitA}-${s.unitB}-${i}`}
                      onMouseEnter={() => onHoverEntity(s.unitA)}
                      onMouseLeave={() => onHoverEntity(null)}
                      className={cn(
                        "rounded-xl border p-2.5 text-xs transition",
                        active
                          ? "border-c9-500 bg-c9-500/15 ring-2 ring-c9-500/40"
                          : "border-slate-200/70 bg-slate-50/70 dark:border-slate-800 dark:bg-slate-950/50"
                      )}
                    >
                      <div className="flex items-center justify-between gap-2 font-semibold">
                        <span className="text-slate-900 dark:text-white">
                          {s.unitA} + {s.unitB}
                        </span>
                        <span
                          className={cn(
                            "font-mono text-[11px]",
                            s.team === "blue"
                              ? "text-c9-600 dark:text-c9-400"
                              : "text-rose-600 dark:text-rose-400"
                          )}
                        >
                          {s.team === "blue" ? "C9" : "OPP"} +{s.bonus.toFixed(1)}
                        </span>
                      </div>
                      <p className="mt-0.5 text-[11px] text-slate-600 dark:text-slate-400">
                        {s.reason}
                      </p>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          <div className="border-t border-slate-200/70 pt-3 dark:border-slate-800/80">
            <div className="flex items-center gap-2 mb-2">
              <CheckCircle2 className="size-4 text-emerald-500" />
              <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                Head-to-Head Counters
              </h3>
            </div>
            {(evaluation?.counters ?? []).length === 0 ? (
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Add opponent picks to evaluate lane and utility counters.
              </p>
            ) : (
              <div className="space-y-2">
                {evaluation!.counters.map((c, i) => {
                  const active = isHighlighted(c.ourUnit) || isHighlighted(c.enemyUnit);
                  return (
                    <div
                      key={`${c.ourUnit}-${c.enemyUnit}-${i}`}
                      onMouseEnter={() => onHoverEntity(c.ourUnit)}
                      onMouseLeave={() => onHoverEntity(null)}
                      className={cn(
                        "rounded-xl border p-2.5 text-xs transition",
                        active
                          ? "border-c9-500 bg-c9-500/15 ring-2 ring-c9-500/40"
                          : "border-slate-200/70 bg-slate-50/70 dark:border-slate-800 dark:bg-slate-950/50"
                      )}
                    >
                      <div className="flex items-center justify-between gap-2 font-semibold">
                        <span className="text-slate-900 dark:text-white">
                          {c.ourUnit} vs {c.enemyUnit}
                        </span>
                        <span
                          className={cn(
                            "font-mono text-[11px]",
                            c.delta >= 0
                              ? "text-emerald-600 dark:text-emerald-400"
                              : "text-rose-600 dark:text-rose-400"
                          )}
                        >
                          {c.delta >= 0 ? `+${c.delta.toFixed(1)}` : c.delta.toFixed(1)}
                        </span>
                      </div>
                      <p className="mt-0.5 text-[11px] text-slate-600 dark:text-slate-400">
                        {c.reason}
                      </p>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
