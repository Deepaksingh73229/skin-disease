'use client'

export default function ConfidenceBadge({ confidence, tier }) {
    return (
        <div className={`shrink-0 flex flex-col items-center justify-center w-16 h-16 rounded-xl border-2 ${tier.badgeBorder} ${tier.badgeBg}`}>
            <span className={`text-xl font-black leading-none tabular-nums ${tier.text}`}>
                {Math.round(confidence)}
            </span>
            <span className={`text-[10px] font-bold ${tier.text} opacity-70`}>%</span>
        </div>
    )
}