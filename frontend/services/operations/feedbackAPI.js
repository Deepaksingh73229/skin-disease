import { endPoints } from "../apis"
import apiConnector from "../apiConnector"

const { FEEDBACK_API } = endPoints

export const submitFeedback = (feedbackData, accessToken) => {
    return async () => {
        try {
            const body = {
                condition:    feedbackData.condition,
                accuracyVote: feedbackData.accuracyVote ?? null,
                rating:       feedbackData.rating       ?? null,
                comment:      feedbackData.comment      ?? null,
                confidence:   feedbackData.confidence   ?? null,
            }

            console.log("Submitting feedback for:", body.condition)

            const response = await apiConnector(
                "POST",
                FEEDBACK_API,
                body,
                accessToken
                    ? { Authorization: `Bearer ${accessToken}` }
                    : null,
                null,
            )

            const data = response.data
            console.log("Feedback response:", data)

            if (!data?.feedbackId) {
                throw new Error("Unexpected response format from feedback API.")
            }

            return data

        } catch (error) {
            if (error.response) {
                const status = error.response.status
                const detail = error.response.data?.detail || "Unknown server error"

                if (status === 422) throw new Error(`Invalid feedback data: ${detail}`)
                if (status === 429) throw new Error("Too many requests. Please wait a moment and try again.")
                if (status === 500) throw new Error(`Server error: ${detail}`)

                throw new Error(detail)
            }

            console.error("Feedback API Error:", error.message || error)
            throw error
        }
    }
}


export const getMyFeedback = (accessToken, skip = 0, limit = 20) => {
    return async () => {
        try {
            if (!accessToken) {
                throw new Error("Authentication required to fetch your feedback.")
            }

            const response = await apiConnector(
                "GET",
                FEEDBACK_API + "/me",
                null,
                { Authorization: `Bearer ${accessToken}` },
                { skip, limit },
            )

            const data = response.data
            console.log("My feedback response:", data)

            if (!Array.isArray(data?.feedbacks)) {
                throw new Error("Unexpected response format from feedback API.")
            }

            return data

        } catch (error) {
            if (error.response) {
                const status = error.response.status
                const detail = error.response.data?.detail || "Unknown server error"

                if (status === 401) throw new Error("Unauthorised. Please sign in again.")
                if (status === 500) throw new Error(`Server error: ${detail}`)

                throw new Error(detail)
            }

            console.error("Get Feedback API Error:", error.message || error)
            throw error
        }
    }
}