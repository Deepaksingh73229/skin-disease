'use client'

import Tips from "@/components/scan/Tips"
import InputSection from "@/components/scan/InputSection"

export default function Scan({ setAnalysisResult, setUploadedImg }) {
    return (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 items-stretch">
            <div className="order-2 lg:order-1">
                <Tips />
            </div>

            <div className="order-1 lg:order-2">
                <InputSection
                    setAnalysisResult={setAnalysisResult}
                    setUploadedImg={setUploadedImg}
                />
            </div>
        </div>
    )
}