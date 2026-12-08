import traceback
import argparse
import csv
import json
import re
import math
import unicodedata

from pathlib import Path
from datetime import datetime

import requests

from database import get_db_connection
from stations import (
    init_stations_table,
    migrate_return_type
)
from sector_detector import get_sector


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

JSON_FILE = BASE_DIR / "returo_bucharest.json"

CSV_FILE = BASE_DIR / "returo_stations_bucharest.csv"

API_URL = (
    "https://website-redesign.development.returosgr.ro"
    "/puncte-de-returnare/api/markers"
)

PARAMS = {
    "ne_lat": 44.55,
    "ne_lng": 26.25,
    "sw_lat": 44.32,
    "sw_lng": 25.93
}

FIELDS = [
    "osm_id",
    "name",
    "address",
    "sector",
    "latitude",
    "longitude",
    "operator",
    "opening_hours",
    "return_type",
    "source"
]


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def normalize(text):

    text = str(text or "").lower().strip()

    text = unicodedata.normalize("NFD", text)

    return "".join(
        character
        for character in text
        if unicodedata.category(character) != "Mn"
    )


def get_value(item, *keys):

    normalized_item = {
        str(key).lower(): value
        for key, value in item.items()
    }

    for key in keys:

        value = normalized_item.get(key.lower())

        if value is not None and value != "":

            return value

    return None


def as_text(value):

    if isinstance(value, (str, int, float)):

        return str(value).strip()

    return ""


# ==========================================
# DOWNLOAD RETURO DATA
# ==========================================

def download_data(refresh=False):

    if JSON_FILE.exists() and not refresh:

        print("Using existing local JSON file.")

        with JSON_FILE.open(
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    print("Downloading RetuRO recycling points...")

    response = requests.get(
        API_URL,

        params=PARAMS,

        headers={
            "Accept": "application/json",
            "User-Agent": "EcoQuest/1.0 Student Project"
        },

        timeout=60
    )

    response.raise_for_status()

    data = response.json()

    with JSON_FILE.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2
        )

    print(f"JSON saved: {JSON_FILE.name}")

    return data


# ==========================================
# EXTRACT RECORDS
# ==========================================

def extract_records(data):

    if isinstance(data, list):

        return [
            item
            for item in data
            if isinstance(item, dict)
        ]

    if isinstance(data, dict):

        for key in [
            "markers",
            "data",
            "results",
            "points",
            "items"
        ]:

            if isinstance(data.get(key), list):

                return extract_records(data[key])

    raise ValueError(
        "Unknown RetuRO response structure."
    )


# ==========================================
# EXTRACT COORDINATES
# ==========================================

def extract_coordinates(item):

    latitude = get_value(
        item,
        "latitude",
        "lat"
    )

    longitude = get_value(
        item,
        "longitude",
        "lng",
        "lon",
        "long"
    )

    # Try nested coordinates

    if latitude is None or longitude is None:

        for key in [
            "position",
            "location",
            "coordinates"
        ]:

            nested = item.get(key)

            if isinstance(nested, dict):

                latitude = get_value(
                    nested,
                    "latitude",
                    "lat"
                )

                longitude = get_value(
                    nested,
                    "longitude",
                    "lng",
                    "lon",
                    "long"
                )

                if (
                    latitude is not None
                    and longitude is not None
                ):

                    break

    try:

        latitude = float(latitude)

        longitude = float(longitude)

    except (TypeError, ValueError):

        return None, None

    if not (
        math.isfinite(latitude)
        and math.isfinite(longitude)
    ):

        return None, None

    return latitude, longitude

# ==========================================
# CHECK BUCHAREST LOCATION
# ==========================================

def is_bucharest(item, address):

    city = as_text(get_value(
        item,
        "city",
        "locality",
        "town",
        "municipality",
        "localitate"
    ))

    county = as_text(get_value(
        item,
        "county",
        "region",
        "judet"
    ))

    city_normalized = normalize(city)

    county_normalized = normalize(county)

    address_normalized = normalize(address)

    # Exclude Ilfov explicitly

    if "ilfov" in county_normalized:

        return False

    if "ilfov" in address_normalized:

        return False

    # Check explicitly identified Bucharest locations

    for value in [
        city_normalized,
        county_normalized
    ]:

        if (
            "bucuresti" in value
            or "bucharest" in value
            or re.fullmatch(
                r"sector(?:ul)?\s*[1-6]",
                value
            )
        ):

            return True

    if city_normalized:

        return False

    if re.search(
        r"\b(bucuresti|bucharest)\b",
        address_normalized
    ):

        return True

    return False


# ==========================================
# CONVERT RETURO RECORDS
# ==========================================

def prepare_stations(records):

    stations = []

    seen_ids = set()

    seen_locations = set()

    skipped = {
        "coordinates": 0,
        "outside_bounds": 0,
        "not_bucharest": 0,
        "missing_address": 0,
        "missing_id": 0,
        "duplicates": 0
    }

    for item in records:

        latitude, longitude = extract_coordinates(
            item
        )

        if latitude is None or longitude is None:

            skipped["coordinates"] += 1

            continue

        if not (
            PARAMS["sw_lat"]
            <= latitude
            <= PARAMS["ne_lat"]

            and

            PARAMS["sw_lng"]
            <= longitude
            <= PARAMS["ne_lng"]
        ):

            skipped["outside_bounds"] += 1

            continue

        address = as_text(get_value(
            item,
            "address",
            "full_address",
            "fullAddress",
            "street_address",
            "street",
            "adresa"
        ))

        if not address:

            skipped["missing_address"] += 1

            continue

        if not is_bucharest(item, address):

            skipped["not_bucharest"] += 1

            continue

        name = as_text(get_value(
            item,
            "name",
            "title",
            "store_name",
            "company_name",
            "companyName",
            "label",
            "denumire"
        ))

        operator = as_text(get_value(
            item,
            "operator",
            "company",
            "company_name",
            "companyName",
            "retailer"
        ))

        if not name:

            name = operator or "SGR Return Point"

        sector = get_sector(
            latitude,
            longitude
        )

        opening_hours = as_text(get_value(
            item,
            "opening_hours",
            "openingHours",
            "schedule",
            "working_hours"
        ))

        original_id = as_text(get_value(
            item,
            "id",
            "marker_id",
            "point_id",
            "uuid",
            "nid"
        ))

        if not original_id:

            skipped["missing_id"] += 1

            continue

        # Reuse the existing osm_id column
        # with a RetuRO-specific identifier.

        station_id = f"returo/{original_id}"

        location_key = (
            normalize(name),
            normalize(address),
            round(latitude, 6),
            round(longitude, 6)
        )

        if (
            station_id in seen_ids
            or location_key in seen_locations
        ):

            skipped["duplicates"] += 1

            continue

        
        seen_ids.add(station_id)

        seen_locations.add(location_key)

        return_type = as_text(
            item.get("type")
        ).upper() or "UNKNOWN"

        stations.append({

            "osm_id": station_id,

            "name": name,

            "address": address,

            "sector": sector,

            "latitude": latitude,

            "longitude": longitude,

            "operator": operator,

            "opening_hours": opening_hours,

            "return_type": return_type,

            "source": "RetuRO"
        })


    print()
    print("Skipped records:")

    for reason, count in skipped.items():

        print(f"  {reason}: {count}")

    return stations


# ==========================================
# SAVE CSV
# ==========================================

def save_csv(stations):

    temporary_file = CSV_FILE.with_suffix(".tmp")

    with temporary_file.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=FIELDS
        )

        writer.writeheader()

        writer.writerows(stations)

    temporary_file.replace(CSV_FILE)

    print(f"CSV saved: {CSV_FILE.name}")


# ==========================================
# IMPORT INTO SQLITE
# ==========================================


def import_into_database(stations):

    init_stations_table()

    migrate_return_type()

    conn = get_db_connection()

    try:

        conn.execute("BEGIN IMMEDIATE")

        before = conn.execute("""
            SELECT COUNT(*)
            FROM recycling_points
        """).fetchone()[0]

        for station in stations:

            conn.execute("""
                INSERT INTO recycling_points (

                    osm_id,
                    name,
                    address,
                    sector,
                    latitude,
                    longitude,
                    operator,
                    opening_hours,
                    return_type,
                    source
                )

                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

                ON CONFLICT(osm_id)

                DO UPDATE SET

                    name = excluded.name,

                    address = excluded.address,

                    sector = excluded.sector,

                    latitude = excluded.latitude,

                    longitude = excluded.longitude,

                    operator = excluded.operator,

                    opening_hours = excluded.opening_hours,

                    return_type = excluded.return_type,

                    source = excluded.source,

                    updated_at = CURRENT_TIMESTAMP
            """, (
                station["osm_id"],
                station["name"],
                station["address"],
                station["sector"],
                station["latitude"],
                station["longitude"],
                station["operator"],
                station["opening_hours"],
                station["return_type"],
                station["source"]
            ))

        after = conn.execute("""
            SELECT COUNT(*)
            FROM recycling_points
        """).fetchone()[0]

        conn.commit()

        print(f"Stations before import: {before}")

        print(f"Stations after import: {after}")

        print(f"New database records: {after - before}")

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()


# ==========================================
# PRINT STATISTICS
# ==========================================

def print_statistics(stations):

    print()
    print("=" * 50)
    print("BUCHAREST SGR STATISTICS")
    print("=" * 50)

    for sector in range(1, 7):

        count = sum(
            station["sector"] == sector
            for station in stations
        )

        print(f"Sector {sector}: {count}")

    unknown = sum(
        station["sector"] is None
        for station in stations
    )

    print(f"Unknown sector: {unknown}")

    print("-" * 50)
    print(f"Total valid points: {len(stations)}")
    print("=" * 50)

    print()
    print("RETURN TYPES")
    print("-" * 50)

    return_types = {}

    for station in stations:

        key = station["return_type"]

        return_types[key] = (
            return_types.get(key, 0) + 1
        )

    for key, count in sorted(return_types.items()):

        print(f"{key}: {count}")

    print("=" * 50)





# ==========================================
# MAIN
# ==========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Download fresh RetuRO data."
    )

    parser.add_argument(
        "--import-db",
        action="store_true",
        help="Import reviewed stations into SQLite."
    )

    args = parser.parse_args()

    print("=" * 50)
    print("ECOQUEST - RETURO STATION IMPORT")
    print("=" * 50)

    try:

        data = download_data(args.refresh)

        records = extract_records(data)

        print(f"Records received: {len(records)}")

        if not records:

            print("No records received.")

            return

        print()
        print("FIRST RECORD:")
        print("-" * 50)

        print(json.dumps(
            records[0],
            ensure_ascii=False,
            indent=2
        ))

        print("-" * 50)

        stations = prepare_stations(records)

        if not stations:

            print()
            print("No valid Bucharest stations found.")
            print("Check the JSON field names.")
            print("Database was not modified.")

            return

        print_statistics(stations)

        save_csv(stations)

        if args.import_db:

            import_into_database(stations)

            print()
            print("IMPORT COMPLETED SUCCESSFULLY!")

        else:

            print()
            print("PREVIEW COMPLETED.")
            print("Database was not modified.")
            print("Review the CSV before importing.")

    except Exception as error:

        print()
        print(f"ERROR: {error}")

        traceback.print_exc()

        raise SystemExit(1)

if __name__ == "__main__":

    main()
