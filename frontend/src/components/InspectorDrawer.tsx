import React, { useState } from "react";
import { X, Database, CheckCircle2, AlertCircle, Cpu, Download, Code2 } from "lucide-react";
import type { DraftEvaluationResponse, GridSchemaDiagnostics } from "../lib/api";

interface InspectorDrawerProps {
  open: boolean;
  onClose: () => void;
  diagnostics: GridSchemaDiagnostics | null;
  rawSeries: Record<string, unknown> | null;
  evaluation: DraftEvaluationResponse | null;
}

export function InspectorDrawer({
  open,
  onClose,
  diagnostics,
  rawSeries,
  evaluation,
}: InspectorDrawerProps) {
  const [showRaw, setShowRaw] = useState(false);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-950/50 backdrop-blur-xs">
      <div
        role="dialog"
        aria-label="GRID Telemetry Inspector Drawer"
        className="flex h-full w-full max-w-md flex-col border-l border-slate-200 bg-white shadow-2xl dark:border-slate-800 dark:bg-[#0B1120]"
      >
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4 dark:border-slate-800">
          <div className="flex items-center gap-2">
            <Database className="size-4 text-c9-500" />
            <h2 className="text-sm font-bold text-slate-900 dark:text-white">
              GRID Telemetry & Engine Inspector
            </h2>
          </div>
          <button
            type="button"
            aria-label="Close inspector"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800"
          >
            <X className="size-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-5 space-y-5">
          {/* Schema Validation */}
          <section className="space-y-2.5">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              GRID Schema Validation
            </h3>
            {diagnostics ? (
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs space-y-2 dark:border-slate-800 dark:bg-slate-900/70">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-slate-600 dark:text-slate-300">
                    {diagnostics.schemaVersion}
                  </span>
                  <span className="inline-flex items-center gap-1 font-semibold text-emerald-600 dark:text-emerald-400">
                    <CheckCircle2 className="size-3.5" /> Validated
                  </span>
                </div>
                <div className="font-mono text-[11px] text-slate-500 dark:text-slate-400 break-all">
                  Series ID: {diagnostics.seriesId}
                </div>
                <div className="grid grid-cols-2 gap-2 pt-1">
                  <div className="rounded-lg bg-white p-2 dark:bg-slate-950/60">
                    <div className="text-[10px] text-slate-500">Games / Maps</div>
                    <div className="font-mono font-bold text-slate-900 dark:text-white">
                      {diagnostics.gameCount}
                    </div>
                  </div>
                  <div className="rounded-lg bg-white p-2 dark:bg-slate-950/60">
                    <div className="text-[10px] text-slate-500">Draft Actions</div>
                    <div className="font-mono font-bold text-slate-900 dark:text-white">
                      {diagnostics.totalDraftActions}
                    </div>
                  </div>
                  <div className="rounded-lg bg-white p-2 dark:bg-slate-950/60">
                    <div className="text-[10px] text-slate-500">Timeline Events</div>
                    <div className="font-mono font-bold text-slate-900 dark:text-white">
                      {diagnostics.totalEvents}
                    </div>
                  </div>
                  <div className="rounded-lg bg-white p-2 dark:bg-slate-950/60">
                    <div className="text-[10px] text-slate-500">Player Rows</div>
                    <div className="font-mono font-bold text-slate-900 dark:text-white">
                      {diagnostics.totalPlayerRows}
                    </div>
                  </div>
                </div>
                {diagnostics.warnings.length > 0 && (
                  <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-2 text-[11px] text-amber-700 dark:text-amber-300 space-y-1">
                    {diagnostics.warnings.map((w, i) => (
                      <div key={i} className="flex items-start gap-1.5">
                        <AlertCircle className="size-3.5 shrink-0 mt-0.5" />
                        <span>{w}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ) : (
              <p className="text-xs text-slate-500">Loading schema diagnostics…</p>
            )}
          </section>

          {/* Engine Telemetry */}
          <section className="space-y-2.5">
            <div className="flex items-center gap-1.5">
              <Cpu className="size-3.5 text-jb-500" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                Win-Probability Engine Diagnostics
              </h3>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs space-y-1.5 dark:border-slate-800 dark:bg-slate-900/70">
              <div className="flex justify-between">
                <span className="text-slate-500">Model Family</span>
                <span className="font-mono text-slate-900 dark:text-white">
                  Additive Log-Odds Sigmoid
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Eval Latency</span>
                <span className="font-mono text-emerald-600 dark:text-emerald-400">
                  {evaluation?.computeTimeMs ?? 0.4} ms
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Output Bounds</span>
                <span className="font-mono text-slate-900 dark:text-white">[5.0%, 95.0%]</span>
              </div>
            </div>
          </section>

          {/* Companion Sample Artifact */}
          <section className="space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Custom GRID Upload Template
            </h3>
            <a
              href="/downloads/sample-grid-lol-scrim.json"
              download
              className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs font-medium text-slate-800 transition hover:border-c9-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200"
            >
              <span>sample-grid-lol-scrim.json (C9 vs G2)</span>
              <Download className="size-3.5 text-c9-500" />
            </a>
          </section>

          {/* Raw GRID JSON Preview */}
          <section className="space-y-2">
            <button
              type="button"
              onClick={() => setShowRaw((s) => !s)}
              className="flex w-full items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs font-semibold text-slate-700 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200"
            >
              <span className="inline-flex items-center gap-1.5">
                <Code2 className="size-3.5 text-c9-500" />
                {showRaw ? "Hide Raw GRID JSON" : "Inspect Raw GRID JSON"}
              </span>
              <span className="font-mono text-[10px] text-slate-400">JSON</span>
            </button>
            {showRaw && rawSeries && (
              <pre className="max-h-72 overflow-auto rounded-xl border border-slate-800 bg-slate-950 p-3 font-mono text-[11px] leading-relaxed text-sky-300">
                {JSON.stringify(rawSeries, null, 2).slice(0, 6000)}
              </pre>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
