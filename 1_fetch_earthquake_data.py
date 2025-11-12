#!/usr/bin/env python3
"""
usgs_get_eq_1900_present.py

Fetch earthquake events from USGS ComCat/FDSN (>= mag 4.5) from 1900 to present,
chunked by year and paged with offset to avoid the 20,000-result cap.
Handles HTTP 429 with exponential backoff.

Outputs: earthquakes_1900_<END_YEAR>_min4.5.csv
"""

import requests
import time
import csv
from datetime import datetime
from tqdm import tqdm  # optional; pip install tqdm

BASE_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
START_YEAR = 1900
END_YEAR = datetime.utcnow().year  # or set a fixed year like 2025
MIN_MAG = 0
MAX_LIMIT = 20000  # documented max
OUT_CSV = f"earthquakes_{START_YEAR}_{END_YEAR}_min{MIN_MAG}.csv"

# Fields we will extract for CSV
CSV_FIELDS = [
    "id", "time_iso", "time_epoch_ms", "latitude", "longitude",
    "depth_km", "magnitude", "mag_type", "place", "url"
]

def fetch_page(params, session, max_retries=6):
    """
    Make one GET request with exponential backoff on 429 or transient errors.
    Returns JSON on success, or raises requests.HTTPError on non-recoverable error.
    """
    backoff = 1.0
    for attempt in range(max_retries):
        resp = session.get(BASE_URL, params=params, timeout=60)
        if resp.status_code == 200:
            return resp.json()
        elif resp.status_code == 429:
            # Too many requests: back off
            wait = backoff
            print(f"429 received. Backing off {wait:.1f}s (attempt {attempt+1}/{max_retries})")
            time.sleep(wait)
            backoff *= 2
            continue
        elif 500 <= resp.status_code < 600:
            # Server error: retry
            wait = backoff
            print(f"Server error {resp.status_code}. Retrying in {wait:.1f}s.")
            time.sleep(wait)
            backoff *= 2
            continue
        else:
            # Other client error: raise
            resp.raise_for_status()
    raise RuntimeError("Max retries exceeded for request (429 or server errors persisted).")

def feature_to_row(feature):
    props = feature.get("properties", {})
    geom = feature.get("geometry", {})
    coords = geom.get("coordinates", [None, None, None])
    event_id = feature.get("id")
    time_ms = props.get("time")  # epoch ms
    try:
        time_iso = datetime.utcfromtimestamp(time_ms / 1000.0).isoformat() + "Z" if time_ms is not None else ""
    except Exception:
        time_iso = ""
    return {
        "id": event_id,
        "time_iso": time_iso,
        "time_epoch_ms": time_ms,
        "longitude": coords[0] if len(coords) > 0 else None,
        "latitude": coords[1] if len(coords) > 1 else None,
        "depth_km": coords[2] if len(coords) > 2 else None,
        "magnitude": props.get("mag"),
        "mag_type": props.get("magType"),
        "place": props.get("place"),
        "url": props.get("url")
    }

def main():
    session = requests.Session()
    # Optional: set a custom User-Agent to identify your script
    session.headers.update({"User-Agent": "usgs-1900-min4.5-fetcher/1.0 (+your-email@example.com)"})

    with open(OUT_CSV, "w", newline='', encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=CSV_FIELDS)
        writer.writeheader()

        years = list(range(START_YEAR, END_YEAR + 1))
        for year in tqdm(years, desc="Years"):
            starttime = f"{year:04d}-01-01"
            endtime = f"{year:04d}-12-31"
            offset = 1
            total_fetched_for_year = 0

            while True:
                params = {
                    "format": "geojson",
                    "starttime": starttime,
                    "endtime": endtime,
                    "minmagnitude": MIN_MAG,
                    "limit": MAX_LIMIT,
                    "offset": offset
                }
                # NOTE: identical requests may be cached by USGS for ~60s; avoid hammering.
                result = fetch_page(params, session)

                features = result.get("features", [])
                if not features:
                    break

                for feat in features:
                    row = feature_to_row(feat)
                    # Reorder to CSV_FIELDS
                    writer.writerow({k: row.get(k) for k in CSV_FIELDS})
                csvfile.flush()

                fetched = len(features)
                total_fetched_for_year += fetched
                # If fewer than limit returned, we are done with this year
                if fetched < MAX_LIMIT:
                    break
                # Otherwise increase offset and continue
                offset += MAX_LIMIT
                # small polite sleep to reduce likelihood of hitting global rate limiting
                time.sleep(0.2)

            print(f"Year {year}: fetched {total_fetched_for_year} events")

    print(f"Done. Saved to {OUT_CSV}")

if __name__ == "__main__":
    main()
