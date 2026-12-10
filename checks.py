"""Download OpenStreetMap data and apply quality rules."""
import json

import pandas as pd
import requests

AREAS = {  # south, west, north, east
    "Madhapur": "17.435,78.375,17.460,78.400",
    "Gachibowli": "17.430,78.335,17.455,78.365",
    "Ameerpet": "17.428,78.438,17.448,78.458",
}
SERVERS = ["https://overpass-api.de/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]


def fetch_elements(area):
    box = AREAS[area]
    query = f"""[out:json][timeout:50];(
      way["highway"~"^(primary|secondary|tertiary|residential)$"]({box});
      nwr["amenity"~"^(hospital|pharmacy|restaurant|bank)$"]({box});
    );out center tags;"""
    for server in SERVERS:
        try:
            r = requests.post(server, data={"data": query}, timeout=60,
                              headers={"User-Agent": "MapSaathi portfolio project"})
            r.raise_for_status()
            return r.json()["elements"]
        except (requests.RequestException, ValueError):
            if server == SERVERS[-1]:
                raise


def find_issues(elements):
    issues, seen = [], {}
    for item in elements:
        tags, point = item.get("tags", {}), item.get("center", item)
        name, kind = tags.get("name", ""), tags.get("amenity") or tags.get("highway")
        found = []
        if not name:
            found.append(("Missing name", "High" if kind == "hospital" else "Medium"))
        if "amenity" in tags:
            if "opening_hours" not in tags:
                found.append(("Missing opening hours", "Low"))
            if name:
                places = seen.setdefault((name.lower().strip(), kind), [])
                if any(abs(a - point["lat"]) < 0.001 and abs(o - point["lon"]) < 0.001 for a, o in places):
                    found.append(("Possible duplicate", "High"))
                places.append((point["lat"], point["lon"]))
        elif "maxspeed" not in tags:
            found.append(("Missing speed limit", "Low"))
        for issue, severity in found:
            issues.append({"id": f"{item['type']}/{item['id']}", "name": name or "unnamed " + kind,
                           "issue": issue, "severity": severity, "lat": point["lat"],
                           "lon": point["lon"], "tags": json.dumps(tags)})
    return pd.DataFrame(issues, columns=["id", "name", "issue", "severity", "lat", "lon", "tags"])
