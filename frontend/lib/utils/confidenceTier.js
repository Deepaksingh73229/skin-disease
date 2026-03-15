import { AlertTriangle, CheckCircle2 } from 'lucide-react'

export const confidenceTier = (confidence) => {
    if (confidence >= 80) return {
        label: 'High',
        Icon: CheckCircle2,
        text: 'text-emerald-600 dark:text-emerald-400',
        bg: 'bg-emerald-50/60 dark:bg-emerald-950/20',
        border: 'border-emerald-200/60 dark:border-emerald-900/40',
        barColor: 'bg-gradient-to-r from-emerald-400 to-emerald-500',
        badgeBorder: 'border-emerald-300 dark:border-emerald-700',
        badgeBg: 'bg-emerald-50 dark:bg-emerald-950/30',
        decorBg: 'bg-emerald-500',
    }

    if (confidence >= 50) return {
        label: 'Moderate',
        Icon: AlertTriangle,
        text: 'text-amber-600 dark:text-amber-400',
        bg: 'bg-amber-50/60 dark:bg-amber-950/20',
        border: 'border-amber-200/60 dark:border-amber-900/40',
        barColor: 'bg-gradient-to-r from-amber-400 to-amber-500',
        badgeBorder: 'border-amber-300 dark:border-amber-700',
        badgeBg: 'bg-amber-50 dark:bg-amber-950/30',
        decorBg: 'bg-amber-500',
    }

    return {
        label: 'Low',
        Icon: AlertTriangle,
        text: 'text-red-500 dark:text-red-400',
        bg: 'bg-red-50/60 dark:bg-red-950/20',
        border: 'border-red-200/60 dark:border-red-900/40',
        barColor: 'bg-gradient-to-r from-red-400 to-red-500',
        badgeBorder: 'border-red-300 dark:border-red-700',
        badgeBg: 'bg-red-50 dark:bg-red-950/30',
        decorBg: 'bg-red-500',
    }
}