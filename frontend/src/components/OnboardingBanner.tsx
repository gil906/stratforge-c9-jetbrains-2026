import React from "react";
import { ChevronDown, ChevronUp, Database, Swords, FileText, Sparkles } from "lucide-react";
import { cn } from "../lib/utils";

interface OnboardingBannerProps {
  open: boolean;
  onToggle: () => void;
  activeStep: 1 | 2 | 3;
  onSelectStep: (step: 1 | 2 | 3) => void;
}

const STEPS = [
  {
    id: 1 as const,
    icon: Database,
    title: "1. Load GRID Series",
    desc: "Switch preloaded pro LoL / VALORANT series or upload custom GRID JSON telemetry.",
  },
  {
    id: 2 as const,
    icon: Swords,
    title: "2. Simulate Live Draft",
    desc: "Lock picks & bans to track real-time win-probability delta, synergies, and counter-picks.",
  },
  {
    id: 3 as const,
    icon: FileText,
    title: "3. Scout & Interrogate",
    desc: "Export automated scouting briefs, inspect VOD timestamps, and query the AI Assistant Coach.",
  },
];

export function OnboardingBanner({
  open,
  onToggle,
  activeStep,
  onSelectStep,
}: OnboardingBannerProps) {
  return (
    <section
      aria-label="Coaching Workflow Guide"
      className="rounded-2xl border border-slate-200/80 bg-white/80 backdrop-blur-sm dark:border-slate-800/80 dark:bg-slate-900/60"
    >
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 sm:px-5">
        <div className="flex items-center gap-2.5 min-w-0">
          <span className="flex size-7 shrink-0 items-center justify-center rounded-lg bg-c9-500/15 text-c9-600 dark:text-c9-400">
            <Sparkles className="size-4" />
          </span>
          <div className="min-w-0">
            <p className="text-sm font-semibold text-slate-900 dark:text-white truncate">
              3-Step Esports Coaching Workflow
            </p>
            <p className="text-xs text-slate-500 dark:text-slate-400 truncate">
              Hover any champion, agent, or player pill to cross-highlight linked insights across panels.
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={onToggle}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
        >
          {open ? (
            <>
              Hide Guide <ChevronUp className="size-3.5" />
            </>
          ) : (
            <>
              Show Guide <ChevronDown className="size-3.5" />
            </>
          )}
        </button>
      </div>

      {open && (
        <div className="grid grid-cols-1 gap-2.5 border-t border-slate-200/80 p-4 dark:border-slate-800/80 md:grid-cols-3 sm:px-5">
          {STEPS.map((step) => {
            const Icon = step.icon;
            const active = activeStep === step.id;
            return (
              <button
                key={step.id}
                type="button"
                onClick={() => onSelectStep(step.id)}
                className={cn(
                  "flex items-start gap-3 rounded-xl border p-3 text-left transition",
                  active
                    ? "border-c9-500/60 bg-c9-500/10 dark:border-c9-400/50 dark:bg-c9-500/10"
                    : "border-slate-200/70 bg-slate-50/70 hover:border-slate-300 dark:border-slate-800 dark:bg-slate-950/40 dark:hover:border-slate-700"
                )}
              >
                <span
                  className={cn(
                    "mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-lg",
                    active
                      ? "bg-c9-500 text-white"
                      : "bg-slate-200/80 text-slate-600 dark:bg-slate-800 dark:text-slate-300"
                  )}
                >
                  <Icon className="size-3.5" />
                </span>
                <div className="min-w-0">
                  <div className="text-xs font-semibold text-slate-900 dark:text-white">
                    {step.title}
                  </div>
                  <p className="mt-0.5 text-xs leading-relaxed text-slate-600 dark:text-slate-400">
                    {step.desc}
                  </p>
                </div>
              </button>
            );
          })}
        </div>
      )}
    </section>
  );
}
