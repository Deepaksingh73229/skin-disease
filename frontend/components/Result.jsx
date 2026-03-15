'use client'

import { useSession } from 'next-auth/react'

import Disclaimer from '@/components/result/Disclaimer'
import ImageSection from '@/components/result/ImageSection'
import DiseaseSection from '@/components/result/DiseaseSection'
import FeedbackSection from '@/components/result/FeedbackSection'
import HospitalSection from '@/components/result/HospitalSection'

export default function ResultSection({
    analysisResult,
    uploadedImg
}) {
    const { data: session } = useSession()

    const { top_prediction, alternatives, raw_scores, message } = analysisResult
    const condition = top_prediction?.condition ?? 'Unknown'

    return (
        <div className="w-full space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
            <Disclaimer />

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                {/* Left Column */}
                <div className="flex flex-col gap-5">
                    <ImageSection uploadedImg={uploadedImg} condition={condition} />

                    <FeedbackSection
                        condition={condition}
                        accessToken={session?.backendAccessToken ?? null}
                    />
                </div>

                {/* Right Column */}
                <div className="flex flex-col gap-5">
                    <DiseaseSection
                        topPrediction={top_prediction}
                        alternatives={alternatives ?? []}
                        rawScores={raw_scores ?? {}}
                        message={message}
                    />

                    <HospitalSection
                        condition={condition}
                        radiusM={5000}
                        limit={3}
                    />
                </div>
            </div>
        </div>
    )
}