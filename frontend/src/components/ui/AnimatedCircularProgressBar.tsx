import React from "react";
import { cn } from "../../lib/utils";

interface AnimatedCircularProgressBarProps {
  max?: number;
  min?: number;
  value: number;
  gaugePrimaryColor: string;
  gaugeSecondaryColor: string;
  className?: string;
  label?: string;
}

export function AnimatedCircularProgressBar({
  max = 100,
  min = 0,
  value,
  gaugePrimaryColor,
  gaugeSecondaryColor,
  className,
  label,
}: AnimatedCircularProgressBarProps) {
  const radius = 42;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(min, Math.min(max, value));
  const pct = (clamped - min) / (max - min);
  const dashOffset = circumference * (1 - pct);

  return (
    <div className={cn("relative flex items-center justify-center size-32", className)}>
      <svg className="size-full -rotate-90" viewBox="0 0 100 100" fill="none">
        <circle
          cx="50"
          cy="50"
          r={radius}
          stroke={gaugeSecondaryColor}
          strokeWidth="9"
          strokeLinecap="round"
        />
        <circle
          cx="50"
          cy="50"
          r={radius}
          stroke={gaugePrimaryColor}
          strokeWidth="9"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
          style={{ transition: "stroke-dashoffset 650ms cubic-bezier(0.22, 1, 0.36, 1), stroke 350ms ease" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
        <span className="text-2xl font-bold tabular-nums tracking-tight text-slate-900 dark:text-white">
          {clamped.toFixed(1)}%
        </span>
        {label && (
          <span className="text-[10px] font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
            {label}
          </span>
        )}
      </div>
    </div>
  );
}
