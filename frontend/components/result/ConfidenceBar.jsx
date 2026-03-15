'use client'

import { useEffect, useRef } from "react"

export default function ConfidenceBar({ confidence, tier }) {
    const ref = useRef(null)

    useEffect(() => {
        if (!ref.current) return
        // Animate width from 0 on mount
        const el = ref.current
        el.style.width = '0%'
        const raf = requestAnimationFrame(() => {
            el.style.transition = 'width 1s cubic-bezier(0.16, 1, 0.3, 1)'
            el.style.width = `${confidence}%`
        })
        return () => cancelAnimationFrame(raf)
    }, [confidence])

    return (
        <div className="h-2 w-full rounded-full bg-neutral-200/70 dark:bg-neutral-800 overflow-hidden">
            <div
                ref={ref}
                className={`h-full rounded-full ${tier.barColor}`}
                style={{ width: 0 }}
            />
        </div>
    )
}
