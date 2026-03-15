'use client'

export default function AlternativeRow({ alt, rank }) {
    return (
        <div className="flex items-center gap-3 py-2 px-3 rounded-xl bg-neutral-50 dark:bg-neutral-800/50 border border-neutral-100 dark:border-neutral-800/80">
            <span className="w-5 h-5 flex items-center justify-center rounded-full bg-neutral-200 dark:bg-neutral-700 text-[10px] font-bold text-neutral-500 dark:text-neutral-400 shrink-0">
                {rank}
            </span>

            <span className="flex-1 text-sm font-medium text-neutral-700 dark:text-neutral-300 truncate">
                {alt.condition}
            </span>

            <span className="text-xs font-mono text-neutral-500 tabular-nums shrink-0">
                {alt.confidence.toFixed(1)}%
            </span>

            <div className="w-16 h-1.5 rounded-full bg-neutral-200 dark:bg-neutral-700 overflow-hidden shrink-0">
                <div
                    className="h-full rounded-full bg-neutral-400 dark:bg-neutral-500 transition-all duration-700"
                    style={{ width: `${alt.confidence}%` }}
                />
            </div>
        </div>
    )
}