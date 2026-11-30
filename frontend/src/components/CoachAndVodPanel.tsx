import React, { useState } from "react";
import { MessageSquare, Send, Film, Clock, CheckCircle2, BookOpen } from "lucide-react";
import type {
  CoachAskResponse,
  DraftEvaluationRequest,
  GameTitle,
  VodReviewCard,
} from "../lib/api";
import { api } from "../lib/api";
import { cn } from "../lib/utils";
import { MagicCard } from "./ui/MagicCard";

interface CoachAndVodPanelProps {
  title: GameTitle;
  opponentTeamId: string;
  opponentName: string;
  seriesId: string;
  draftContext: DraftEvaluationRequest;
  vodCards: VodReviewCard[];
  hoveredEntity: string | null;
  onHoverEntity: (entity: string | null) => void;
}

export function CoachAndVodPanel({
  title,
  opponentTeamId,
  opponentName,
  seriesId,
  draftContext,
  vodCards,
  hoveredEntity,
  onHoverEntity,
}: CoachAndVodPanelProps) {
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [coachRes, setCoachRes] = useState<CoachAskResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selectedCardId, setSelectedCardId] = useState<string | null>(null);

  const oppPossessive = opponentName.endsWith("s") ? `${opponentName}'` : `${opponentName}'s`;

  const quickPrompts =
    title === "lol"
      ? [
          `What are ${oppPossessive} early jungle pathing habits and top bans?`,
          `What is our best counter-pick in the current live draft?`,
          `Which VOD timestamps had the biggest negative win-prob swings?`,
        ]
      : [
          `How do we punish ${oppPossessive} force-buy economy and attack site splits?`,
          `What is our strongest next agent pick for ${draftContext.mapName ?? "Haven"}?`,
          `Which VOD rounds should we drill in post-match review?`,
        ];

  const submitQuestion = async (q: string) => {
    const trimmed = q.trim();
    if (!trimmed) return;
    setQuestion(trimmed);
    setAsking(true);
    setError(null);
    try {
      const res = await api.askCoach({
        question: trimmed,
        title,
        opponentTeamId,
        seriesId,
        draftContext,
      });
      setCoachRes(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to query Assistant Coach.");
    } finally {
      setAsking(false);
    }
  };

  const isHighlighted = (card: VodReviewCard) =>
    Boolean(
      hoveredEntity &&
        (hoveredEntity.toLowerCase() === card.actor.toLowerCase() ||
          hoveredEntity.toLowerCase() === card.unit.toLowerCase())
    );

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 min-w-0">
      {/* Assistant Coach Tactical Q&A */}
      <MagicCard className="lg:col-span-6 shadow-sm">
        <div className="p-4 sm:p-5 flex flex-col h-full">
          <div className="flex items-center justify-between gap-2 mb-3">
            <div className="flex items-center gap-2">
              <MessageSquare className="size-4 text-c9-500" />
              <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                AI Assistant Coach — Tactical Q&A
              </h3>
            </div>
            <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 dark:text-emerald-300">
              GRID Cited
            </span>
          </div>

          <div className="flex flex-wrap gap-1.5 mb-3">
            {quickPrompts.map((prompt) => (
              <button
                key={prompt}
                type="button"
                onClick={() => submitQuestion(prompt)}
                className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-left text-[11px] font-medium text-slate-700 transition hover:border-c9-500/60 hover:bg-c9-500/10 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-c9-400"
              >
                {prompt}
              </button>
            ))}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              submitQuestion(question);
            }}
            className="flex gap-2"
          >
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder={`Ask about ${opponentName} bans, pathing, draft counters, or VOD swings…`}
              className="flex-1 min-w-0 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-900 focus:border-c9-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-white"
            />
            <button
              type="submit"
              disabled={asking || question.trim().length < 3}
              className="inline-flex items-center gap-1.5 rounded-xl bg-c9-500 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-c9-600 disabled:opacity-40 shrink-0"
            >
              <Send className="size-3.5" /> {asking ? "…" : "Ask"}
            </button>
          </form>

          {error && (
            <div className="mt-3 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-700 dark:text-rose-300">
              {error}
            </div>
          )}

          {coachRes ? (
            <div className="mt-4 space-y-3">
              <div className="rounded-xl border border-slate-200/80 bg-slate-50/80 p-3.5 text-xs leading-relaxed text-slate-800 whitespace-pre-line dark:border-slate-800 dark:bg-slate-950/60 dark:text-slate-200">
                {coachRes.answer.replace(/\*\*/g, "")}
              </div>

              {coachRes.recommendedActions.length > 0 && (
                <div>
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1.5">
                    Actionable Coaching Calls
                  </div>
                  <ul className="space-y-1.5">
                    {coachRes.recommendedActions.map((act, idx) => (
                      <li
                        key={idx}
                        className="flex items-start gap-2 text-xs text-slate-700 dark:text-slate-300"
                      >
                        <CheckCircle2 className="size-3.5 text-emerald-500 shrink-0 mt-0.5" />
                        <span>{act}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {coachRes.citations.length > 0 && (
                <div>
                  <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1.5">
                    <BookOpen className="size-3" /> GRID Match Evidence ({coachRes.confidence.toFixed(0)}% conf)
                  </div>
                  <div className="space-y-1.5">
                    {coachRes.citations.map((c, idx) => (
                      <div
                        key={idx}
                        className="rounded-lg border border-slate-200/70 bg-white px-2.5 py-2 text-[11px] text-slate-600 dark:border-slate-800 dark:bg-slate-900/70 dark:text-slate-400"
                      >
                        <span className="font-mono font-semibold text-c9-600 dark:text-c9-400">
                          G{c.gameNumber} · {c.mapName} @ {c.timestamp}
                        </span>{" "}
                        — {c.evidence}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="mt-4 rounded-xl border border-dashed border-slate-300/80 p-4 text-xs text-slate-500 dark:border-slate-700/80 dark:text-slate-400">
              Select a quick coaching prompt above or type a tactical question. Answers combine your current Live Draft state with parsed GRID telemetry and cite exact match timestamps.
            </div>
          )}
        </div>
      </MagicCard>

      {/* Post-Match VOD Timestamp Review Cards */}
      <MagicCard className="lg:col-span-6 shadow-sm">
        <div className="p-4 sm:p-5">
          <div className="flex items-center justify-between gap-2 mb-3">
            <div className="flex items-center gap-2">
              <Film className="size-4 text-jb-500" />
              <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                Post-Match VOD Timestamp Review Cards
              </h3>
            </div>
            <span className="font-mono text-xs text-slate-500 dark:text-slate-400">
              {vodCards.length} Moments
            </span>
          </div>

          <div className="space-y-2.5 max-h-[520px] overflow-y-auto pr-1">
            {vodCards.map((card) => {
              const highlighted = isHighlighted(card) || selectedCardId === card.id;
              return (
                <div
                  key={card.id}
                  onClick={() => setSelectedCardId(selectedCardId === card.id ? null : card.id)}
                  onMouseEnter={() => onHoverEntity(card.unit)}
                  onMouseLeave={() => onHoverEntity(null)}
                  className={cn(
                    "rounded-xl border p-3 transition cursor-pointer",
                    highlighted
                      ? "border-c9-500 bg-c9-500/15 ring-2 ring-c9-500/40"
                      : "border-slate-200/80 bg-slate-50/70 hover:border-slate-300 dark:border-slate-800 dark:bg-slate-950/50 dark:hover:border-slate-700"
                  )}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="inline-flex items-center gap-1 rounded-md bg-slate-900 px-2 py-0.5 font-mono text-[11px] font-semibold text-white dark:bg-slate-800">
                        <Clock className="size-3 text-c9-400" /> {card.timestampDisplay}
                      </span>
                      <span className="rounded-md bg-slate-200/80 px-1.5 py-0.5 text-[10px] font-semibold text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                        G{card.gameNumber} · {card.mapName}
                      </span>
                      <span
                        className={cn(
                          "rounded-full px-2 py-0.5 text-[10px] font-bold uppercase",
                          card.severity === "critical"
                            ? "bg-rose-500/20 text-rose-700 dark:text-rose-300"
                            : card.severity === "positive"
                            ? "bg-emerald-500/20 text-emerald-700 dark:text-emerald-300"
                            : "bg-amber-500/20 text-amber-700 dark:text-amber-300"
                        )}
                      >
                        {card.severity}
                      </span>
                    </div>

                    <span
                      className={cn(
                        "font-mono text-xs font-bold tabular-nums",
                        card.winProbDelta >= 0
                          ? "text-emerald-600 dark:text-emerald-400"
                          : "text-rose-600 dark:text-rose-400"
                      )}
                    >
                      {card.winProbDelta >= 0 ? `+${card.winProbDelta.toFixed(1)}%` : `${card.winProbDelta.toFixed(1)}%`}
                    </span>
                  </div>

                  <div className="mt-1.5 text-xs font-semibold text-slate-900 dark:text-white break-words">
                    {card.headline}
                  </div>
                  <p className="mt-1 text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                    {card.coachingTakeaway}
                  </p>

                  <div className="mt-2 flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-200/60 dark:border-slate-800/80">
                    <span className="text-[11px] text-slate-500 dark:text-slate-400">
                      <strong className="text-slate-700 dark:text-slate-200">Drill:</strong> {card.drillFocus}
                    </span>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        submitQuestion(
                          `Analyze the Game ${card.gameNumber} (${card.mapName}) event at ${card.timestampDisplay} involving ${card.actor} on ${card.unit}. How should Cloud9 adjust?`
                        );
                      }}
                      className="text-[11px] font-semibold text-c9-600 hover:underline dark:text-c9-400 shrink-0"
                    >
                      Ask Coach →
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </MagicCard>
    </div>
  );
}
