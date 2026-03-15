'use client'

import { useState } from "react"

import Scan from "@/components/Scan"
import Result from "@/components/Result"

export default function Analyze() {
    const [analysisResult, setAnalysisResult] = useState(null)
    const [uploadedImg, setUploadedImg] = useState(null)

    return (
        <div className="pt-24 pb-10 max-w-7xl mx-auto">
            {
                !analysisResult ? (
                    <div>
                        <Scan
                            setAnalysisResult={setAnalysisResult}
                            setUploadedImg={setUploadedImg}
                        />
                    </div>
                ) : (
                    <div>
                        <Result
                            uploadedImg={uploadedImg}
                            analysisResult={analysisResult}
                        />
                    </div>
                )
            }
        </div>
    )
}