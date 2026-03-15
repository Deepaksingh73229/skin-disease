'use client'

export default function AccuracyBtn({ children, active, onClick, variant }) {
    const positiveStyles = active
        ? 'border-sky-400/20 bg-sky-50 dark:bg-sky-950/30 text-sky-700 dark:text-sky-300'
        : 'border-neutral-200 dark:border-neutral-800 text-neutral-600 dark:text-neutral-400 hover:border-sky-300 hover:bg-sky-600/20'
    const negativeStyles = active
        ? 'border-red-400/20 bg-red-50 dark:bg-red-950/30 text-red-700 dark:text-red-300'
        : 'border-neutral-200 dark:border-neutral-800 text-neutral-600 dark:text-neutral-400 hover:border-red-300 hover:bg-red-600/20'

    return (
        <button
            type="button"
            onClick={onClick}
            className={[
                'flex-1 flex items-center justify-center gap-2 py-1.5 px-3 rounded-lg border text-sm font-medium transition-all duration-150 cursor-pointer',
                variant === 'positive' ? positiveStyles : negativeStyles,
            ].join(' ')}
        >
            {children}
        </button>
    )
}