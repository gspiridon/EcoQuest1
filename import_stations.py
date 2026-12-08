
import csv
import json

from pathlib import Path
from urllib.request import Request, urlopen

from database import get_db_connection
from stations import init_stations_table


CSV_FILE = Path(__file__).parent / "stations_bucharest.csv"


# KNOWN RECYCLING LOCATIONS

STATIONS = [
    {
        "osm_id": "node/11641004875",
        "name": "Kaufland - SGR Return Point",
        "address": "Strada Turnu Magurele 70-90, Bucharest",
        "sector": 4,
        "operator": "Kaufland"
    },
    {
        "osm_id": "way/1337757559",
        "name": "Kaufland - SGR Return Point",
        "address": "Soseaua Colentina 6, Bucharest",
        "sector": 2,
        "operator": "Kaufland"
    },
    {
        "osm_id": "node/10753725160",
        "name": "Bottle Return Point",
        "address": "Soseaua Straulesti 69F, Bucharest",
        "sector": 1,
        "operator": ""
    },
    {
        "osm_id": "node/10969574552",
        "name": "Bottle Return Point",
        "address": "Soseaua Straulesti 68, Bucharest",
        "sector": 1,
        "operator": ""
    }
]


FIELDS = [
    "osm_id",
    "name",
    "address",
    "sector",
    "latitude",
    "longitude",
    "operator",
    "opening_hours",
    "source"
]


# DOWNLOAD COORDINATES

def get_coordinates(osm_id):

    element_type, element_id = osm_id.split("/")

    url = (
        "https://api.openstreetmap.org/api/0.6/"
        f"{osm_id}.json"
    )

    if element_type == "way":

        url = (
            "https://api.openstreetmap.org/api/0.6/"
            f"{osm_id}/full.json"
        )

    request = Request(
        url,
        headers={
            "User-Agent": "EcoQuestStudentProject/1.0",
            "Accept": "application/json"
        }
    )

    with urlopen(request, timeout=20) as response:

        data = json.loads(
            response.read().decode("utf-8")
        )

    elements = data.get("elements", [])

    if element_type == "node":

        for element in elements:

            if (
                element["type"] == "node"
                and str(element["id"]) == element_id
            ):

                return (
                    element["lat"],
                    element["lon"]
                )

    if element_type == "way":

        nodes = [
            element
            for element in elements
            if element["type"] == "node"
        ]

        if nodes:

            latitude = sum(
                node["lat"] for node in nodes
            ) / len(nodes)

            longitude = sum(
                node["lon"] for node in nodes
            ) / len(nodes)

            return latitude, longitude

    raise ValueError("Coordinates unavailable.")


# GENERATE LOCAL CSV FILE

def create_csv():

    rows = []

    for station in STATIONS:

        print(f"Downloading: {station['address']}")

        try:

            latitude, longitude = get_coordinates(
                station["osm_id"]
            )

            row = station.copy()

            row["latitude"] = latitude
            row["longitude"] = longitude
            row["opening_hours"] = ""
            row["source"] = "OpenStreetMap"

            rows.append(row)

            print("Coordinates found.")

        except Exception as error:

            print(f"Could not retrieve coordinates: {error}")

    if not rows:

        print("No coordinates were downloaded.")

        return False

    with CSV_FILE.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=FIELDS
        )

        writer.writeheader()

        writer.writerows(rows)

    print(f"CSV file created with {len(rows)} stations.")

    return True


# IMPORT LOCAL CSV INTO SQLITE

def import_stations():

    init_stations_table()

    if not CSV_FILE.exists():

        print("Creating local station dataset...")

        if not create_csv():

            print("Import cancelled.")
            print("Existing database records preserved.")

            return

    conn = get_db_connection()

    imported = 0

    try:

        with CSV_FILE.open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            for station in reader:

                latitude = float(
                    station["latitude"]
                )

                longitude = float(
                    station["longitude"]
                )

                sector = (
                    int(station["sector"])
                    if station["sector"].strip()
                    else None
                )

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
                        source
                    )

                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)

                    ON CONFLICT(osm_id) DO UPDATE SET

                        name = excluded.name,

                        address = excluded.address,

                        sector = excluded.sector,

                        latitude = excluded.latitude,

                        longitude = excluded.longitude,

                        operator = excluded.operator,

                        opening_hours = excluded.opening_hours,

                        source = excluded.source,

                        updated_at = CURRENT_TIMESTAMP

                """, (
                    station["osm_id"],
                    station["name"],
                    station["address"],
                    sector,
                    latitude,
                    longitude,
                    station["operator"],
                    station["opening_hours"],
                    station["source"]
                ))

                imported += 1

        conn.commit()

        total = conn.execute("""
            SELECT COUNT(*) AS total
            FROM recycling_points
        """).fetchone()["total"]

        print()
        print("=" * 45)
        print("IMPORT COMPLETED")
        print("=" * 45)
        print(f"Processed locations: {imported}")
        print(f"Total locations in database: {total}")
        print("=" * 45)

    except Exception as error:

        conn.rollback()

        print(f"Import error: {error}")
        print("Existing database records preserved.")

    finally:

        conn.close()


if __name__ == "__main__":

    import_stations()
