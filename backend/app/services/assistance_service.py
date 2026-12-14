from __future__ import annotations

from typing import List

import httpx

from app.core.config import get_settings
from app.schemas.notification import NearbyAssistanceItem, NearbyAssistanceResponse
from app.services.gps_service import haversine_m


SAMPLE_ASSISTANCE_OFFSETS = [
    ("Police Assistance Post (Sample)", "police", 0.0042, 0.0031, "Sample Civic Plaza Road"),
    ("City General Hospital (Sample)", "hospital", -0.0036, 0.0052, "Sample Medical Avenue"),
    ("Metro Transit Hub (Sample)", "transit", 0.0021, -0.0044, "Sample Central Station"),
    ("24x7 Women Help Desk Kiosk (Sample)", "assistance_point", -0.0024, -0.0028, "Sample Market Square"),
    ("Community Health Clinic (Sample)", "hospital", 0.0061, -0.0018, "Sample Park Link Road"),
    ("Regional Bus Terminal (Sample)", "transit", -0.0051, 0.0015, "Sample Highway Junction"),
]

SAMPLE_DISCLAIMER = (
    "Reference sample locations generated relative to the current map coordinates for demonstration. "
    "NIRVAA cannot guarantee that any listed facility is currently open, staffed, or safe."
)

OSM_DISCLAIMER = (
    "Public data retrieved from OpenStreetMap Overpass API. NIRVAA cannot verify real-time "
    "operating hours, staffing, or safety conditions at any listed location."
)


async def fetch_nearby_assistance(
    latitude: float, longitude: float, radius_m: int = 2500
) -> NearbyAssistanceResponse:
    settings = get_settings()
    if settings.NEARBY_ASSISTANCE_PROVIDER == "overpass":
        try:
            items = await _query_overpass(latitude, longitude, radius_m)
            if items:
                return NearbyAssistanceResponse(
                    latitude=latitude,
                    longitude=longitude,
                    radius_m=radius_m,
                    data_source="OpenStreetMap Overpass API",
                    disclaimer=OSM_DISCLAIMER,
                    items=items,
                )
        except Exception:
            pass

    items: List[NearbyAssistanceItem] = []
    for idx, (name, category, dlat, dlng, addr) in enumerate(SAMPLE_ASSISTANCE_OFFSETS):
        ilat = round(latitude + dlat, 6)
        ilng = round(longitude + dlng, 6)
        dist = round(haversine_m(latitude, longitude, ilat, ilng), 1)
        if dist <= max(radius_m, 2500):
            items.append(
                NearbyAssistanceItem(
                    id=f"sample-{idx + 1}",
                    name=name,
                    category=category,
                    latitude=ilat,
                    longitude=ilng,
                    distance_m=dist,
                    address=addr,
                    data_source="NIRVAA Clearly-Labeled Sample Dataset",
                    is_sample_data=True,
                    verification_disclaimer=SAMPLE_DISCLAIMER,
                )
            )
    items.sort(key=lambda x: x.distance_m)
    return NearbyAssistanceResponse(
        latitude=latitude,
        longitude=longitude,
        radius_m=radius_m,
        data_source="NIRVAA Clearly-Labeled Sample Dataset",
        disclaimer=SAMPLE_DISCLAIMER,
        items=items,
    )


async def _query_overpass(
    latitude: float, longitude: float, radius_m: int
) -> List[NearbyAssistanceItem]:
    query = f"""
    [out:json][timeout:6];
    (
      node["amenity"="police"](around:{radius_m},{latitude},{longitude});
      node["amenity"="hospital"](around:{radius_m},{latitude},{longitude});
      node["railway"="station"](around:{radius_m},{latitude},{longitude});
      node["amenity"="bus_station"](around:{radius_m},{latitude},{longitude});
    );
    out body 12;
    """
    async with httpx.AsyncClient(timeout=6.0) as client:
        resp = await client.post("https://overpass-api.de/api/interpreter", data={"data": query})
        resp.raise_for_status()
        data = resp.json()

    items: List[NearbyAssistanceItem] = []
    for el in data.get("elements", []):
        tags = el.get("tags", {})
        amenity = tags.get("amenity")
        category = "transit"
        if amenity == "police":
            category = "police"
        elif amenity == "hospital":
            category = "hospital"
        ilat = float(el["lat"])
        ilng = float(el["lon"])
        items.append(
            NearbyAssistanceItem(
                id=f"osm-{el['id']}",
                name=tags.get("name", f"OSM {category.title()}"),
                category=category,
                latitude=ilat,
                longitude=ilng,
                distance_m=round(haversine_m(latitude, longitude, ilat, ilng), 1),
                address=tags.get("addr:street", "OpenStreetMap coordinate"),
                data_source="OpenStreetMap Overpass API",
                is_sample_data=False,
                verification_disclaimer=OSM_DISCLAIMER,
            )
        )
    items.sort(key=lambda x: x.distance_m)
    return items
