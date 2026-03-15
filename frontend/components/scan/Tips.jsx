'use client'

import { Separator } from "@/components/ui/separator"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Sun, Maximize, Focus, Ban, CheckCircle2, AlertTriangle } from 'lucide-react'

export default function TipsSection() {
    const tips = [
        {
            icon: <Sun className="w-5 h-5 text-amber-500" />,
            title: "Ensure Good Lighting",
            description: "Natural daylight is best. Avoid harsh flashes or deep shadows that can alter the skin's natural colour."
        },
        {
            icon: <Focus className="w-5 h-5 text-emerald-500" />,
            title: "Keep it in Focus",
            description: "Tap your screen to focus. Blurry images make it difficult for the AI to analyse skin textures accurately."
        },
        {
            icon: <Maximize className="w-5 h-5 text-indigo-500" />,
            title: "Center the Condition",
            description: "Place the affected area in the middle of the frame, leaving a small border of healthy skin for context."
        },
        {
            icon: <Ban className="w-5 h-5 text-red-500" />,
            title: "Remove Obstructions",
            description: "Move hair out of the way and ensure the skin is clean—free of makeup, lotions, or temporary marks."
        }
    ]

    return (
        <Card className="border-neutral-200/50 dark:border-neutral-800/50 bg-white/60 dark:bg-neutral-900/40 backdrop-blur-xl shadow-lg">
            <CardHeader className=" bg-neutral-50/50 dark:bg-neutral-950/50">
                <CardTitle className="text-xl font-bold flex items-center gap-2">
                    <CheckCircle2 className="w-5 h-5 text-emerald-500" />
                    Image Capture Guidelines
                </CardTitle>

                <CardDescription className="ml-7">
                    Follow these tips to help the AI provide the most accurate analysis possible.
                </CardDescription>
            </CardHeader>

            <Separator></Separator>

            <CardContent className="flex flex-col gap-5">
                {/* Warning Banner */}
                <div className="flex items-start gap-3 p-4 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900/50">
                    <AlertTriangle className="w-5 h-5 text-amber-600 dark:text-amber-500 shrink-0 mt-0.5" />

                    <p className="text-sm text-amber-800 dark:text-amber-300 leading-relaxed">
                        <strong>Disclaimer:</strong> This tool provides an AI-assisted probability analysis, not a medical diagnosis. Always consult a certified dermatologist for medical advice.
                    </p>
                </div>

                {/* Tips List */}
                <div className="flex flex-col gap-0.5">
                    {
                        tips.map((tip, index) => (
                            <div
                                key={index}
                                className="flex items-start gap-5 px-3 py-2 hover:bg-neutral-50 dark:hover:bg-neutral-800/50 rounded-xl transition-colors"
                            >
                                <div className="p-2 bg-white dark:bg-neutral-900 rounded-lg shadow-sm border border-neutral-100 dark:border-neutral-800 shrink-0">
                                    {tip.icon}
                                </div>

                                <div className="flex flex-col">
                                    <p className="font-semibold text-neutral-900 dark:text-neutral-100">
                                        {tip.title}
                                    </p>

                                    <p className="text-sm font-sans text-neutral-600 dark:text-neutral-400">
                                        {tip.description}
                                    </p>
                                </div>
                            </div>
                        ))
                    }
                </div>
            </CardContent>
        </Card>
    )
}