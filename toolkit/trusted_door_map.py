"""Trusted-door map data: places people already trust, with permission.

No personal data. A door is public-facing organization data only, with a
permission status and review expiry. Default search hides doors without
granted permission so a map never becomes cold outreach or implied consent.
"""
from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path

CATEGORIES = {"library", "legal_aid", "benefits", "mutual_aid", "union",
              "clinic", "food", "shelter", "utility", "government", "other"}
PERMISSIONS = {"granted", "pending", "declined", "unknown"}


def validate_door(door: dict, today: date | None = None) -> list[str]:
    today = today or date.today()
    errs = []
    for key in ("id", "name", "category", "lat", "lon", "permission",
                "source_url", "verified_on", "review_by", "services"):
        if key not in door:
            errs.append(f"missing {key}")
    if errs:
        return errs
    if door["category"] not in CATEGORIES:
        errs.append("bad category")
    if door["permission"] not in PERMISSIONS:
        errs.append("bad permission")
    if not (-90 <= float(door["lat"]) <= 90 and -180 <= float(door["lon"]) <= 180):
        errs.append("bad coordinates")
    if not str(door["source_url"]).startswith("https://"):
        errs.append("source_url must be https")
    try:
        if date.fromisoformat(door["review_by"]) < today:
            errs.append("expired: reverify before showing")
        if date.fromisoformat(door["verified_on"]) > today:
            errs.append("verified_on in future")
    except ValueError:
        errs.append("dates must be YYYY-MM-DD")
    if not isinstance(door["services"], list) or not door["services"]:
        errs.append("services must be non-empty list")
    # Map data is organizations, never a person's home or case.
    if door.get("residential") or door.get("person_name"):
        errs.append("personal/residential door forbidden")
    return errs


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def nearest(doors: list[dict], lat: float, lon: float, category: str | None = None,
            include_unpermitted: bool = False, today: date | None = None,
            limit: int = 10) -> list[dict]:
    out = []
    for door in doors:
        if validate_door(door, today):
            continue
        if not include_unpermitted and door["permission"] != "granted":
            continue
        if category and door["category"] != category:
            continue
        out.append({**door, "distance_km": round(
            haversine_km(lat, lon, float(door["lat"]), float(door["lon"])), 2)})
    return sorted(out, key=lambda d: d["distance_km"])[:limit]


def to_geojson(doors: list[dict], today: date | None = None) -> dict:
    features = []
    for door in doors:
        if validate_door(door, today) or door["permission"] != "granted":
            continue
        props = {k: v for k, v in door.items() if k not in {"lat", "lon"}}
        features.append({"type": "Feature", "properties": props,
                         "geometry": {"type": "Point",
                                      "coordinates": [door["lon"], door["lat"]]}})
    return {"type": "FeatureCollection", "features": features}


def load(path: str | Path) -> list[dict]:
    return json.loads(Path(path).read_text())["doors"]
