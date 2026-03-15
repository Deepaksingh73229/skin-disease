"""
services/hospital.py

Finds nearby hospitals and skin-care clinics using the OpenStreetMap
Overpass API — completely free, no API key or account required.
"""

import math
import logging
from dataclasses import dataclass

import httpx

logger = logging.getLogger(__name__)

# ── Config ────────────────────────────────────────────────────────────────────

_OVERPASS_URL = "https://overpass-api.de/api/interpreter"
_OSM_URL      = "https://www.openstreetmap.org/{osm_type}/{osm_id}"
_MAPS_URL     = "https://maps.google.com/?q={lat},{lon}"

DEFAULT_RADIUS_M = 5_000   # 5 km
DEFAULT_LIMIT    = 5
MAX_LIMIT        = 20


# ── Disease → OSM speciality tags ────────────────────────────────────────────
# The base query always includes hospitals, clinics, and dermatology specialists.
# Disease-specific entries append further speciality tags to the Overpass filter.
# Labels match CLASS_NAMES in services/inference.py.

_BASE_SPECIALITIES = ["dermatology", "skin"]

_EXTRA_SPECIALITIES: dict[str, list[str]] = {
    "SkinCancer":        ["oncology"],
    "Actinic_Keratosis": ["oncology"],
    "Benign_tumors":     ["oncology"],
    "Vascular_Tumors":   ["oncology", "vascular"],
    "Lupus":             ["rheumatology"],
    "Vasculitis":        ["rheumatology"],
    "Psoriasis":         ["rheumatology"],
    "Eczema":            ["allergology"],
    "DrugEruption":      ["allergology"],
    "Candidiasis":       ["infectious_diseases"],
}


# ── Data model ────────────────────────────────────────────────────────────────

@dataclass
class NearbyHospital:
    name:          str
    address:       str | None
    amenity:       str | None
    speciality:    str | None
    phone:         str | None
    website:       str | None
    opening_hours: str | None
    latitude:      float
    longitude:     float
    distance_km:   float
    osm_id:        int
    osm_type:      str
    osm_url:       str
    maps_url:      str


# ── Overpass query builder ────────────────────────────────────────────────────

def _build_query(lat: float, lon: float, radius_m: int, disease: str) -> str:
    """
    Build an Overpass QL query that fetches hospitals, clinics, and
    healthcare facilities with specialities relevant to the given disease.
    """
    extra        = _EXTRA_SPECIALITIES.get(disease, [])
    specialities = _BASE_SPECIALITIES + extra
    spec_regex   = "|".join(specialities)
    around       = f"around:{radius_m},{lat},{lon}"

    return f"""
[out:json][timeout:20];
(
  node["amenity"~"hospital|clinic"]({around});
  way["amenity"~"hospital|clinic"]({around});
  node["healthcare"="doctor"]["healthcare:speciality"~"{spec_regex}",i]({around});
  way["healthcare"="doctor"]["healthcare:speciality"~"{spec_regex}",i]({around});
  node["healthcare"="centre"]["healthcare:speciality"~"{spec_regex}",i]({around});
  way["healthcare"="centre"]["healthcare:speciality"~"{spec_regex}",i]({around});
);
out center tags;
"""


# ── Element parser ────────────────────────────────────────────────────────────

def _build_address(tags: dict) -> str | None:
    """Assemble a readable address string from OSM addr:* tags."""
    parts = [
        tags.get("addr:housenumber"),
        tags.get("addr:street"),
        tags.get("addr:suburb"),
        tags.get("addr:city"),
        tags.get("addr:state"),
    ]
    joined = ", ".join(p for p in parts if p)
    return joined or None


def _parse_element(el: dict, user_lat: float, user_lon: float) -> NearbyHospital | None:
    """
    Convert a raw Overpass element (node or way) into a NearbyHospital.
    Returns None for unnamed places or elements missing coordinates.
    """
    tags = el.get("tags", {})
    name = tags.get("name") or tags.get("name:en")
    if not name:
        return None

    osm_type = el.get("type", "node")
    if osm_type == "way":
        center  = el.get("center", {})
        h_lat   = center.get("lat")
        h_lon   = center.get("lon")
    else:
        h_lat = el.get("lat")
        h_lon = el.get("lon")

    if h_lat is None or h_lon is None:
        return None

    osm_id = el.get("id", 0)
    return NearbyHospital(
        name          = name,
        address       = _build_address(tags),
        amenity       = tags.get("amenity") or tags.get("healthcare"),
        speciality    = tags.get("healthcare:speciality"),
        phone         = tags.get("phone") or tags.get("contact:phone"),
        website       = tags.get("website") or tags.get("contact:website"),
        opening_hours = tags.get("opening_hours"),
        latitude      = h_lat,
        longitude     = h_lon,
        distance_km   = round(_haversine_km(user_lat, user_lon, h_lat, h_lon), 2),
        osm_id        = osm_id,
        osm_type      = osm_type,
        osm_url       = _OSM_URL.format(osm_type=osm_type, osm_id=osm_id),
        maps_url      = _MAPS_URL.format(lat=h_lat, lon=h_lon),
    )


# ── Distance helper ───────────────────────────────────────────────────────────

def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R     = 6_371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a     = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lon / 2) ** 2
    )
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# ── Public API ────────────────────────────────────────────────────────────────

async def search_nearby_hospitals(
    lat:      float,
    lon:      float,
    disease:  str,
    radius_m: int = DEFAULT_RADIUS_M,
    limit:    int = DEFAULT_LIMIT,
) -> list[NearbyHospital]:
    """
    Query OpenStreetMap Overpass API for hospitals and clinics near the
    client, filtered by disease-relevant healthcare specialities.

    Args:
        lat:      Client latitude (decimal degrees).
        lon:      Client longitude (decimal degrees).
        disease:  Predicted skin disease label (e.g. 'Acne', 'SkinCancer').
        radius_m: Search radius in metres (max 50 000).
        limit:    Maximum hospitals to return.

    Returns:
        List of NearbyHospital dataclasses sorted by ascending distance_km.

    Raises:
        httpx.HTTPError: Network-level failure contacting the Overpass API.
        RuntimeError:    Overpass API returned an unexpected HTTP error.
    """
    radius_m = min(radius_m, 50_000)
    query    = _build_query(lat, lon, radius_m, disease)

    logger.info(
        "Overpass Nearby Search | disease=%s radius=%dm lat=%.4f lon=%.4f",
        disease, radius_m, lat, lon,
    )

    async with httpx.AsyncClient(timeout=25.0) as client:
        response = await client.post(_OVERPASS_URL, data={"data": query})
        response.raise_for_status()
        data = response.json()

    hospitals: list[NearbyHospital] = []
    seen_ids: set[int]              = set()

    for element in data.get("elements", []):
        osm_id = element.get("id")
        if osm_id in seen_ids:
            continue
        seen_ids.add(osm_id)

        hospital = _parse_element(element, lat, lon)
        if hospital is not None:
            hospitals.append(hospital)

    hospitals.sort(key=lambda h: h.distance_km)
    return hospitals[:limit]
