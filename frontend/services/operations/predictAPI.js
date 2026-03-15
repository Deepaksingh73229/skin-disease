import { endPoints } from "../apis"
import apiConnector from "../apiConnector"

const { PREDICT_API } = endPoints

export const predictSkinDisease = (imageFile, accessToken) => {
    return async () => {
        try {
            const formData = new FormData()
            formData.append("file", imageFile)

            console.log("Sending image to:", PREDICT_API)
            console.log("File name:", imageFile.name, "| Size:", (imageFile.size / 1024).toFixed(1), "KB")

            const response = await apiConnector(
                "POST",
                PREDICT_API,
                formData,
                {
                    Authorization: `Bearer ${accessToken}`,
                }
            )

            const data = response.data
            console.log("Prediction response:", data)

            if (!data?.top_prediction) {
                throw new Error("Unexpected response format from prediction API.")
            }

            return data

        } catch (error) {
            if (error.response) {
                const status = error.response.status
                const detail = error.response.data?.detail || "Unknown server error"

                if (status === 401) throw new Error("Unauthorised. Please sign in again.")
                if (status === 415) throw new Error("Unsupported file type. Use JPEG, PNG, or WEBP.")
                if (status === 413) throw new Error("Image is too large. Maximum size is 20 MB.")
                if (status === 422) throw new Error(`Image could not be processed: ${detail}`)
                if (status === 500) throw new Error(`Server error: ${detail}`)

                throw new Error(detail)
            }

            // Network error -> backend unreachable, timeout, etc.
            console.error("Predict API Error:", error.message || error)
            throw error
        }
    }
}