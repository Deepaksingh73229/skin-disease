from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from services.hospital import (
    DEFAULT_LIMIT,
    DEFAULT_RADIUS_M,
    MAX_LIMIT,
    NearbyHospital,
    search_nearby_hospitals,
)

router = APIRouter(prefix="/api/v1", tags=["hospitals"])


# ── Response schemas ──────────────────────────────────────────────────────────

class HospitalItem(BaseModel):
    name:          str
    address:       str | None = None
    amenity:       str | None = Field(None, description="OSM amenity type (e.g. 'hospital', 'clinic').")
    speciality:    str | None = Field(None, description="Healthcare speciality if tagged in OSM.")
    phone:         str | None = None
    website:       str | None = None
    opening_hours: str | None = None
    latitude:      float
    longitude:     float
    distance_km:   float      = Field(..., description="Straight-line distance from client in km.")
    osm_id:        int        = Field(..., description="OpenStreetMap element ID.")
    osm_type:      str        = Field(..., description="OSM element type: 'node' or 'way'.")
    osm_url:       str        = Field(..., description="OpenStreetMap page for this place.")
    maps_url:      str        = Field(..., description="Google Maps link for this location (no API key).")


class HospitalSearchResponse(BaseModel):
    disease:   str              = Field(..., description="Disease label used for the search.")
    total:     int              = Field(..., description="Number of hospitals returned.")
    hospitals: list[HospitalItem]


# ── Route ─────────────────────────────────────────────────────────────────────

@router.get(
    "/hospitals",
    response_model=HospitalSearchResponse,
    summary="Search nearby hospitals for a skin disease condition",
    description=(
        "Returns a list of nearby hospitals and clinics best suited for treating "
        "the given skin condition, sourced from **OpenStreetMap** via the Overpass "
        "API and ranked by straight-line distance from the client.\n\n"
        "- `disease` should be the label returned by the `/predict` endpoint.\n"
        "- `lat` and `lon` are required — use the browser Geolocation API to obtain them.\n"
        "- Increase `radius_m` if too few results are returned in dense areas."
    ),
)
async def search_hospitals(
    disease: Annotated[
        str,
        Query(
            description=(
                "Predicted skin disease label from the /predict endpoint "
                "(e.g. 'Acne', 'Psoriasis', 'SkinCancer')."
            ),
            min_length=1,
            max_length=100,
        ),
    ],
    lat: Annotated[
        float,
        Query(
            description="Client latitude in decimal degrees (e.g. 28.6139).",
            ge=-90.0,
            le=90.0,
        ),
    ],
    lon: Annotated[
        float,
        Query(
            description="Client longitude in decimal degrees (e.g. 77.2090).",
            ge=-180.0,
            le=180.0,
        ),
    ],
    radius_m: Annotated[
        int,
        Query(
            description="Search radius in metres. Min 500, max 50 000.",
            ge=500,
            le=50_000,
        ),
    ] = DEFAULT_RADIUS_M,
    limit: Annotated[
        int,
        Query(
            description=f"Maximum hospitals to return (1–{MAX_LIMIT}).",
            ge=1,
            le=MAX_LIMIT,
        ),
    ] = DEFAULT_LIMIT,
):
    # ── 1. Call service layer ──────────────────────────────────────────────
    try:
        results: list[NearbyHospital] = await search_nearby_hospitals(
            lat=lat,
            lon=lon,
            disease=disease,
            radius_m=radius_m,
            limit=limit,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Hospital search failed: {exc}",
        )

    # ── 2. Build response ──────────────────────────────────────────────────
    hospitals = [
        HospitalItem(
            name          = h.name,
            address       = h.address,
            amenity       = h.amenity,
            speciality    = h.speciality,
            phone         = h.phone,
            website       = h.website,
            opening_hours = h.opening_hours,
            latitude      = h.latitude,
            longitude     = h.longitude,
            distance_km   = h.distance_km,
            osm_id        = h.osm_id,
            osm_type      = h.osm_type,
            osm_url       = h.osm_url,
            maps_url      = h.maps_url,
        )
        for h in results
    ]

    return HospitalSearchResponse(
        disease   = disease,
        total     = len(hospitals),
        hospitals = hospitals,
    )
