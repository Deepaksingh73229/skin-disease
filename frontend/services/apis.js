const BASE_URL = process.env.NEXT_PUBLIC_BACKEND_URL

// endpoints
export const endPoints = {
    PREDICT_API: `${BASE_URL}/api/v1/predict`,
    HOSPITAL_API: `${BASE_URL}/api/v1/hospitals`,
    FEEDBACK_API: `${BASE_URL}/api/v1/feedback`,
}