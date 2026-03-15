'use client'

export default function StatusPlaceholder({ icon, text, sub }) {
    return (
        <div className="flex flex-col items-center gap-1 py-2 text-center">
            <div>{icon}</div>

            <p className="text-sm font-medium text-neutral-600 dark:text-neutral-400">{text}</p>

            {
                sub && <p className="text-xs text-neutral-400 max-w-xs">{sub}</p>
            }
        </div>
    )
}