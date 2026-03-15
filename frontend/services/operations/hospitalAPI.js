import { endPoints } from "../apis"
import apiConnector from "../apiConnector"

const { HOSPITAL_API } = endPoints

export const searchNearbyHospitals = (
    disease,
    lat,
    lon,
    accessToken,
    radiusM = 5000,
    limit = 3,
) => {
    return async () => {
        try {
            const params = {
                disease,
                lat,
                lon,
                radius_m: radiusM,
                limit,
            }

            console.log("Searching hospitals for:", disease, "| lat:", lat, "lon:", lon)

            const response = await apiConnector(
                "GET",
                HOSPITAL_API,
                null,
                accessToken ? { Authorization: `Bearer ${accessToken}` } : null,
                params,
            )

            const data = response.data
            console.log("Hospital search response:", data)

            if (!Array.isArray(data?.hospitals)) {
                throw new Error("Unexpected response format from hospital API.")
            }

            return data

        } catch (error) {
            if (error.response) {
                const status = error.response.status
                const detail = error.response.data?.detail || "Unknown server error"

                if (status === 422) throw new Error(`Invalid parameters: ${detail}`)
                if (status === 500) throw new Error(`Server error: ${detail}`)
                if (status === 503) throw new Error(`Hospital search service unavailable: ${detail}`)

                throw new Error(detail)
            }

            console.error("Hospital API Error:", error.message || error)
            throw error
        }
    }
}
