'use client'

import { Activity, Info, ChevronRight, Microscope } from 'lucide-react'

import ConfidenceBar from "./ConfidenceBar"
import AlternativeRow from "./AlternativeRow"
import ConfidenceBadge from "./ConfidenceBadge"
import { confidenceTier } from "@/lib/utils/confidenceTier"

export default function DiseaseSection({
  topPrediction,
  alternatives = [],
  rawScores = {},
  message,
}) {
  if (!topPrediction) return null

  const { condition, confidence } = topPrediction
  const tier = confidenceTier(confidence)

  return (
    <div className="rounded-2xl border border-neutral-200/60 dark:border-neutral-800/60 bg-white dark:bg-neutral-900 shadow-sm overflow-hidden">
      <div className="flex items-center gap-2.5 px-5 py-4 border-b border-neutral-100 dark:border-neutral-800">
        <div className="p-1.5 rounded-lg bg-sky-50 dark:bg-sky-950/50">
          <Microscope className="w-4 h-4 text-sky-600 dark:text-sky-400" />
        </div>

        <h2 className="text-sm font-extrabold text-neutral-800 dark:text-neutral-200">
          AI Diagnosis Report
        </h2>
      </div>

      <div className="p-5 space-y-6">
        <div className={`relative rounded-xl p-4 border ${tier.bg} ${tier.border} overflow-hidden`}>
          <div className={`absolute inset-0 opacity-[0.03] ${tier.decorBg}`} />

          <div className="relative space-y-3">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-widest text-neutral-500 dark:text-neutral-400 mb-1">
                  Top Diagnosis
                </p>

                <h3 className="text-2xl font-bold text-neutral-900 dark:text-neutral-50 leading-tight">
                  {condition}
                </h3>
              </div>

              <ConfidenceBadge confidence={confidence} tier={tier} />
            </div>

            {/* Confidence bar */}
            <ConfidenceBar confidence={confidence} tier={tier} />

            {/* Tier label */}
            <div className={`flex items-center gap-1.5 text-xs font-medium ${tier.text}`}>
              <tier.Icon className="w-3.5 h-3.5" />
              {tier.label} confidence
            </div>
          </div>
        </div>

        {/* Advisory message */}
        {
          message && (
            <div className="flex items-start gap-3 rounded-xl border border-amber-200/70 bg-amber-50/60 dark:border-amber-900/40 dark:bg-amber-950/20 p-3.5 text-sm text-amber-800 dark:text-amber-300">
              <Info className="w-4 h-4 mt-0.5 shrink-0" />
              <p className="leading-relaxed">{message}</p>
            </div>
          )
        }

        {/* Alternative conditions */}
        {
          alternatives.length > 0 && (
            <div className="space-y-2.5">
              <p className="text-[11px] font-semibold uppercase tracking-widest text-neutral-400">
                Other Possibilities
              </p>

              <div className="space-y-2">
                {alternatives.map((alt, i) => (
                  <AlternativeRow key={alt.condition} alt={alt} rank={i + 2} />
                ))}
              </div>
            </div>
          )
        }

        {/* Raw score breakdown */}
        {
          Object.keys(rawScores).length > 0 && (
            <details className="group">
              <summary className="flex items-center gap-2 cursor-pointer text-xs font-medium text-neutral-500 dark:text-neutral-400 hover:text-neutral-700 dark:hover:text-neutral-300 transition-colors select-none list-none">
                <Activity className="w-3.5 h-3.5" />
                Full probability breakdown
                <ChevronRight className="w-3 h-3 ml-auto transition-transform group-open:rotate-90" />
              </summary>

              <div className="mt-3 space-y-2 pt-3 border-t border-neutral-100 dark:border-neutral-800">
                {
                  Object.entries(rawScores)
                    .sort(([, a], [, b]) => b - a)
                    .map(([label, score]) => (
                      <div key={label} className="space-y-0.5">
                        <div className="flex justify-between text-xs text-neutral-600 dark:text-neutral-400">
                          <span>{label}</span>
                          <span className="font-mono tabular-nums">{score.toFixed(1)}%</span>
                        </div>

                        <div className="h-1 rounded-full bg-neutral-100 dark:bg-neutral-800 overflow-hidden">
                          <div
                            className="h-full rounded-full bg-sky-400 dark:bg-sky-600 transition-all duration-500"
                            style={{ width: `${score}%` }}
                          />
                        </div>
                      </div>
                    ))
                }
              </div>
            </details>
          )
        }
      </div>
    </div>
  )
}