'use client'

export default function InfoRow({ icon, label }) {
    return (
        <div className="flex items-start gap-2 text-xs text-neutral-600 dark:text-neutral-400">
            <span className="mt-0.5 shrink-0 text-neutral-400">{icon}</span>
            <span className="leading-relaxed">{label}</span>
        </div>
    )
}