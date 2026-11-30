import React from "react";
import { Download, ShieldBan, Target, Users, Compass, AlertTriangle } from "lucide-react";
import type { ScoutingReport } from "../lib/api";
import { cn } from "../lib/utils";
import { MagicCard } from "./ui/MagicCard";
import { NumberTicker } from "./ui/NumberTicker";

interface ScoutingReportPanelProps {
  report: ScoutingReport | null;
  loading: boolean;
  hoveredEntity: string | null;
  onHoverEntity: (entity: string | null) => void;
}

export function ScoutingReportPanel({
  report,
  loading,
  hoveredEntity,
  onHoverEntity,
}: ScoutingReportPanelProps) {
  const isHighlighted = (name: string) =>
    Boolean(hoveredEntity && hoveredEntity.toLowerCase() === name.toLowerCase());

  if (loading && !report) {
    return (
      <div className="rounded-2xl border border-slate-200/80 bg-white p-6 text-sm text-slate-500 dark:border-slate-800 dark:bg-[#0D1424] dark:text-slate-400">
        Generating GRID automated scouting brief…
      </div>
    );
  }

  if (!report) {
    return (
      <div className="rounded-2xl border border-slate-200/80 bg-white p-6 text-sm text-slate-500 dark:border-slate-800 dark:bg-[#0D1424] dark:text-slate-400">
        Select an opponent team to generate a multi-series scouting report.
      </div>
    );
  }

  const mdUrl = `/api/scouting/${encodeURIComponent(report.teamId)}/export?format=markdown`;
  const jsonUrl = `/api/scouting/${encodeURIComponent(report.teamId)}/export?format=json`;

  return (
    <div className="space-y-4 min-w-0">
      {/* Executive Opponent Header */}
      <MagicCard className="shadow-sm">
        <div className="p-4 sm:p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-lg bg-jb-500/15 px-2.5 py-0.5 text-xs font-bold text-jb-600 dark:text-indigo-300">
                  {report.teamTag}
                </span>
                <h2 className="text-base sm:text-lg font-bold text-slate-900 dark:text-white">
                  Automated Scouting Brief: {report.teamName}
                </h2>
              </div>
              <p className="mt-2 text-xs sm:text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                {report.executiveSummary}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2 shrink-0">
              <a
                href={mdUrl}
                download
                className="inline-flex items-center gap-1.5 rounded-lg bg-c9-500 px-3 py-1.5 text-xs font-semibold text-white shadow-sm transition hover:bg-c9-600"
              >
                <Download className="size-3.5" /> Brief (.md)
              </a>
              <a
                href={jsonUrl}
                download
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                <Download className="size-3.5" /> Brief (.json)
              </a>
            </div>
          </div>

          <div className="mt-4 grid grid-cols-2 sm:grid-cols-4 gap-2.5">
            <div className="rounded-xl border border-slate-200/70 bg-slate-50/80 p-3 dark:border-slate-800 dark:bg-slate-950/50">
              <div className="text-[11px] text-slate-500 dark:text-slate-400">Threat Index</div>
              <div className="mt-0.5 text-xl font-bold text-slate-900 dark:text-white">
                <NumberTicker value={report.threatRating} decimalPlaces={0} suffix="/100" />
              </div>
            </div>
            <div className="rounded-xl border border-slate-200/70 bg-slate-50/80 p-3 dark:border-slate-800 dark:bg-slate-950/50">
              <div className="text-[11px] text-slate-500 dark:text-slate-400">GRID Win Rate</div>
              <div className="mt-0.5 text-xl font-bold text-c9-600 dark:text-c9-400">
                <NumberTicker value={report.overallWinRate} decimalPlaces={1} suffix="%" />
              </div>
            </div>
            <div className="rounded-xl border border-slate-200/70 bg-slate-50/80 p-3 dark:border-slate-800 dark:bg-slate-950/50">
              <div className="text-[11px] text-slate-500 dark:text-slate-400">Sample Size</div>
              <div className="mt-0.5 text-xl font-bold text-slate-900 dark:text-white tabular-nums">
                {report.gamesAnalyzed} {report.title === "lol" ? "Games" : "Maps"}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200/70 bg-slate-50/80 p-3 dark:border-slate-800 dark:bg-slate-950/50">
              <div className="text-[11px] text-slate-500 dark:text-slate-400">Top Ban Target</div>
              <div className="mt-0.5 text-base font-bold text-rose-600 dark:text-rose-400 truncate">
                {report.banPriorities[0]?.unit ?? "N/A"}
              </div>
            </div>
          </div>
        </div>
      </MagicCard>

      {/* Early-Game Pathing / Economy Patterns + Ban Priorities */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Early-Game / Economy Patterns */}
        <div className="lg:col-span-6 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm dark:border-slate-800/80 dark:bg-[#0D1424] min-w-0">
          <div className="flex items-center gap-2 mb-3">
            <Compass className="size-4 text-c9-500" />
            <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
              {report.title === "lol"
                ? "Early-Game Pathing & Objective Patterns"
                : "Economy, Pistol & Attack Site Tendencies"}
            </h3>
          </div>
          <div className="space-y-2.5">
            {report.earlyPatterns.map((ep) => (
              <div
                key={ep.metric}
                className="rounded-xl border border-slate-200/70 bg-slate-50/70 p-3 dark:border-slate-800 dark:bg-slate-950/50"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-slate-800 dark:text-slate-100">
                    {ep.metric}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <span className="font-mono text-xs font-bold text-slate-900 dark:text-white">
                      {ep.value}
                    </span>
                    <span
                      className={cn(
                        "rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase",
                        ep.signal === "threat"
                          ? "bg-rose-500/15 text-rose-700 dark:text-rose-300"
                          : ep.signal === "exploitable"
                          ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
                          : "bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300"
                      )}
                    >
                      {ep.signal}
                    </span>
                  </div>
                </div>
                <p className="mt-1 text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                  {ep.detail}
                </p>
              </div>
            ))}
          </div>
        </div>

        {/* Ban Priorities */}
        <div className="lg:col-span-6 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm dark:border-slate-800/80 dark:bg-[#0D1424] min-w-0">
          <div className="flex items-center gap-2 mb-3">
            <ShieldBan className="size-4 text-rose-500" />
            <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
              Ranked Ban & Draft Denial Priorities
            </h3>
          </div>
          <div className="space-y-2">
            {report.banPriorities.map((b) => {
              const active = isHighlighted(b.unit);
              return (
                <div
                  key={b.unit}
                  onMouseEnter={() => onHoverEntity(b.unit)}
                  onMouseLeave={() => onHoverEntity(null)}
                  className={cn(
                    "rounded-xl border p-3 transition cursor-default",
                    active
                      ? "border-c9-500 bg-c9-500/15 ring-2 ring-c9-500/40"
                      : "border-slate-200/70 bg-slate-50/70 dark:border-slate-800 dark:bg-slate-950/50"
                  )}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-semibold text-slate-900 dark:text-white">
                        {b.unit}
                      </span>
                      <span className="text-[11px] text-slate-500 dark:text-slate-400">
                        {b.role}
                      </span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <span className="font-mono text-[11px] text-slate-600 dark:text-slate-300">
                        {b.presencePct.toFixed(0)}% pres · {b.opponentWinRate.toFixed(0)}% WR
                      </span>
                      <span
                        className={cn(
                          "rounded-full px-2 py-0.5 text-[10px] font-bold uppercase",
                          b.tier === "Must-Ban"
                            ? "bg-rose-500/20 text-rose-700 dark:text-rose-300"
                            : b.tier === "High Priority"
                            ? "bg-amber-500/20 text-amber-700 dark:text-amber-300"
                            : "bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300"
                        )}
                      >
                        {b.tier}
                      </span>
                    </div>
                  </div>
                  <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">{b.rationale}</p>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Player Tendencies & Cloud9 Game-Plan Adjustments */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-8 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm dark:border-slate-800/80 dark:bg-[#0D1424] min-w-0">
          <div className="flex items-center gap-2 mb-3">
            <Users className="size-4 text-jb-500" />
            <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
              Roster Pools & Player Tendencies
            </h3>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            {report.playerTendencies.map((p) => {
              const playerActive =
                isHighlighted(p.handle) || p.signatureUnits.some((u) => isHighlighted(u));
              return (
                <div
                  key={p.handle}
                  onMouseEnter={() => onHoverEntity(p.handle)}
                  onMouseLeave={() => onHoverEntity(null)}
                  className={cn(
                    "rounded-xl border p-3 transition",
                    playerActive
                      ? "border-c9-500 bg-c9-500/15 ring-2 ring-c9-500/40"
                      : "border-slate-200/70 bg-slate-50/70 dark:border-slate-800 dark:bg-slate-950/50"
                  )}
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="min-w-0">
                      <span className="text-sm font-bold text-slate-900 dark:text-white">
                        {p.handle}
                      </span>
                      <span className="ml-1.5 text-[11px] text-slate-500 dark:text-slate-400">
                        {p.role}
                      </span>
                    </div>
                    <span className="font-mono text-xs font-semibold text-c9-600 dark:text-c9-400">
                      {p.primaryMetricLabel} {p.primaryMetricValue}
                    </span>
                  </div>
                  <div className="mt-2 flex flex-wrap gap-1">
                    {p.signatureUnits.map((unit) => (
                      <span
                        key={unit}
                        onMouseEnter={(e) => {
                          e.stopPropagation();
                          onHoverEntity(unit);
                        }}
                        onMouseLeave={() => onHoverEntity(null)}
                        className={cn(
                          "rounded-full border px-2 py-0.5 text-[11px] font-medium transition cursor-default",
                          isHighlighted(unit)
                            ? "border-c9-500 bg-c9-500 text-white"
                            : "border-slate-300 bg-white text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                        )}
                      >
                        {unit}
                      </span>
                    ))}
                  </div>
                  <p className="mt-2 text-[11px] text-slate-600 dark:text-slate-400 leading-relaxed">
                    {p.scoutingNote}
                  </p>
                </div>
              );
            })}
          </div>
        </div>

        <div className="lg:col-span-4 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm dark:border-slate-800/80 dark:bg-[#0D1424] min-w-0 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 mb-3">
              <Target className="size-4 text-emerald-500" />
              <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                Cloud9 Counter Game-Plan
              </h3>
            </div>
            <ul className="space-y-2.5">
              {report.gamePlanCounters.map((item, idx) => (
                <li
                  key={idx}
                  className="flex items-start gap-2 rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-2.5 text-xs text-slate-700 dark:text-slate-200"
                >
                  <span className="mt-0.5 flex size-4 shrink-0 items-center justify-center rounded-full bg-emerald-500/20 font-mono text-[10px] font-bold text-emerald-700 dark:text-emerald-300">
                    {idx + 1}
                  </span>
                  <span className="leading-relaxed">{item}</span>
                </li>
              ))}
            </ul>
          </div>

          {report.mapOrSideSplits.length > 0 && (
            <div className="mt-4 border-t border-slate-200/70 pt-3 dark:border-slate-800/80">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-700 dark:text-slate-300 mb-2">
                <AlertTriangle className="size-3.5 text-amber-500" />
                {report.title === "lol" ? "Side Win Splits" : "Map Pool Splits"}
              </div>
              <div className="space-y-1.5">
                {report.mapOrSideSplits.map((s) => (
                  <div
                    key={s.label}
                    className="flex items-center justify-between text-xs text-slate-600 dark:text-slate-400"
                  >
                    <span>{s.label}</span>
                    <span className="font-mono font-semibold text-slate-900 dark:text-white">
                      {s.wins}W–{s.games - s.wins}L ({s.winRate.toFixed(0)}%)
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
