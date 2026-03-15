export const getPosition = async () => {
    return new Promise((resolve) => {
        if (!navigator?.geolocation) { resolve(null); return }
        navigator.geolocation.getCurrentPosition(
            (pos) => resolve({ lat: pos.coords.latitude, lon: pos.coords.longitude }),
            () => resolve(null),
            { timeout: 8000, maximumAge: 120_000 },
        )
    })
}